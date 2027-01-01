from argparse import ArgumentParser, SUPPRESS
from configparser import ConfigParser
from pathlib import Path
import readline
from worklog.hledger_completer import HledgerCompleter
from worklog import paths
import shlex
import subprocess
import sys
from arrow import Arrow
from worklog.timeclock import Timeclock
from shutil import copyfile


def report(logfile, account=None, begin=None, end=None, interval="daily", tree=False,
           historical=False, empty=False, depth=None):
    cmd = ['hledger', 'bal', '-f', str(logfile), '--' + interval]
    cmd += ['--begin', begin or Arrow.now().shift(weeks=-1).format('YYYY-MM-DD')]
    if end:
        cmd += ['--end', end]
    cmd += ['--average', '--row-total']
    if tree:
        cmd.append('--tree')
    if historical:
        cmd.append('--historical')
    if empty:
        cmd.append('--empty')
    if depth is not None:
        cmd += ['--depth', str(depth)]
    if account:
        cmd.append(account)
    subprocess.run(cmd)


def add_config_option(parser, default=SUPPRESS):
    "Adds --config to a (sub)parser without disturbing the top-level default"
    parser.add_argument("-c", "--config", help="config file", default=default)


def build_parser():
    parser = ArgumentParser(prog="work")
    add_config_option(parser, default=None)
    parser.add_argument("-v", "--verbose", help="verbose mode", action="store_true")

    subparsers = parser.add_subparsers(dest="command")

    edit_parser = subparsers.add_parser("edit", aliases=["e"], help="open the worklog for editing")
    add_config_option(edit_parser)

    archive_parser = subparsers.add_parser(
        "archive", aliases=["a"], help="archive the current worklog and start a new one")
    add_config_option(archive_parser)
    archive_parser.add_argument("filename", help="path to save the archived worklog at")
    archive_parser.add_argument(
        "--clear", help="after archiving, clear the current worklog to start fresh", action="store_true")

    report_parser = subparsers.add_parser(
        "report", aliases=["r"], help="show a work report (uses hledger)")
    add_config_option(report_parser)
    report_parser.add_argument(
        "account", nargs="?", help="restrict report to this account")
    report_parser.add_argument(
        "-b", "--begin", help="report begin date (hledger date syntax); default 1 week ago")
    report_parser.add_argument(
        "-e", "--end", help="report end date (hledger date syntax)")
    report_parser.add_argument(
        "-t", "--tree", help="show accounts as a tree (passed to hledger)", action="store_true")
    report_parser.add_argument(
        "-H", "--historical", help="include prior transactions when accumulating balances (passed to hledger)",
        action="store_true")
    report_parser.add_argument(
        "-E", "--empty", help="show accounts with zero balance (passed to hledger)", action="store_true")
    report_parser.add_argument(
        "-d", "--depth", help="limit report to this many levels of accounts (passed to hledger as --depth; "
        "note hledger itself has no short flag for this, so -d is local to work)", type=int)
    interval = report_parser.add_mutually_exclusive_group()
    interval.add_argument("--daily", dest="interval", action="store_const", const="daily")
    interval.add_argument("--weekly", dest="interval", action="store_const", const="weekly")
    interval.add_argument("--monthly", dest="interval", action="store_const", const="monthly")
    interval.add_argument("--yearly", dest="interval", action="store_const", const="yearly")
    report_parser.set_defaults(interval="daily")
    return parser


def has_open_session(logpath):
    "True if the last entry in the worklog is a clock-in with no matching clock-out"
    lines = [line for line in logpath.read_text().splitlines() if line.strip()]
    return bool(lines) and lines[-1].startswith(Timeclock.IN + ' ')


def archive(logpath, filename, clear=False, verbose=False):
    dest = paths.expand(filename)
    if dest.exists():
        sys.exit("work: {} already exists; not overwriting it".format(dest))
    if clear and has_open_session(logpath):
        sys.exit("work: the worklog has an open session (logged in with no log out); "
                 "log out or edit the worklog before clearing it")
    copyfile(logpath, dest)
    if verbose:
        print("Archived {} as {}".format(logpath, dest))
    if clear:
        logpath.write_text('')
        if verbose:
            print("Cleared {}".format(logpath))


def main():
    parser = build_parser()
    opts = parser.parse_args()

    configpath = paths.expand(opts.config) if opts.config else paths.default_config_path()
    if opts.config is None:
        paths.migrate_legacy_config(configpath, verbose=opts.verbose)

    config = ConfigParser()
    if configpath.exists():
        if opts.verbose:
            print("Reading config file at {}".format(configpath))
        config.read(configpath)
    else:
        # Only the logfile is written out; the editor defaults to $VISUAL/$EDITOR at runtime
        config.read_dict({'WORKLOG': {'logfile': str(paths.default_logfile_path())}})
        configpath.parent.mkdir(parents=True, exist_ok=True)
        with configpath.open('w') as cf:
            config.write(cf)
        if opts.verbose:
            print("Created config file at {}".format(configpath))

    logpath = paths.expand(config.get('WORKLOG', 'logfile', fallback=str(paths.default_logfile_path())))
    logpath = paths.migrate_legacy_logfile(config, configpath, logpath, verbose=opts.verbose)
    editor = config.get('WORKLOG', 'editor', fallback=None) or paths.default_editor()

    if not logpath.exists():
        if opts.verbose:
            print("Creating worklog file at {}".format(logpath))
        logpath.parent.mkdir(parents=True, exist_ok=True)
        logpath.touch()

    if opts.command in ("archive", "a"):
        archive(logpath, opts.filename, clear=opts.clear, verbose=opts.verbose)
    if opts.command in ("edit", "e"):
        subprocess.run(shlex.split(editor) + [str(logpath)])
    if opts.command in ("report", "r"):
        report(logpath, account=opts.account, begin=opts.begin, end=opts.end, interval=opts.interval,
               tree=opts.tree, historical=opts.historical, empty=opts.empty, depth=opts.depth)
    if not opts.command:
        completer = HledgerCompleter(logpath)
        completer.install()
        tc = Timeclock(logpath)
        tc.on_log_out(lambda: report(logpath))
        tc.console()
        print("\n")


if __name__ == "__main__":
    main()
