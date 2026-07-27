from argparse import ArgumentParser
from configparser import ConfigParser
from pathlib import Path
import readline
from worklog.hledger_completer import HledgerCompleter
from worklog import paths
import subprocess
from arrow import Arrow
from worklog.timeclock import Timeclock
from shutil import copyfile


def report(logfile, account=None, begin=None, end=None, interval="daily"):
    cmd = ['hledger', 'bal', '-f', str(logfile), '--' + interval]
    cmd += ['--begin', begin or Arrow.now().shift(weeks=-1).format('YYYY-MM-DD')]
    if end:
        cmd += ['--end', end]
    cmd += ['--average', '--row-total']
    if account:
        cmd.append(account)
    subprocess.run(cmd)


def build_parser():
    parser = ArgumentParser(prog="work")
    parser.add_argument("-c", "--config", help="config file", default=None)
    parser.add_argument("-e", "--edit", help="open work log for editing", action="store_true")
    parser.add_argument("-a", "--archive", help="save current worklog file at filename")
    parser.add_argument("-v", "--verbose", help="verbose mode", action="store_true")

    subparsers = parser.add_subparsers(dest="command")
    report_parser = subparsers.add_parser(
        "report", aliases=["r"], help="show a work report (uses hledger)")
    report_parser.add_argument(
        "account", nargs="?", help="restrict report to this account")
    report_parser.add_argument(
        "-b", "--begin", help="report begin date (hledger date syntax); default 1 week ago")
    report_parser.add_argument(
        "-e", "--end", help="report end date (hledger date syntax)")
    interval = report_parser.add_mutually_exclusive_group()
    interval.add_argument("--daily", dest="interval", action="store_const", const="daily")
    interval.add_argument("--weekly", dest="interval", action="store_const", const="weekly")
    interval.add_argument("--monthly", dest="interval", action="store_const", const="monthly")
    interval.add_argument("--yearly", dest="interval", action="store_const", const="yearly")
    report_parser.set_defaults(interval="daily")
    return parser


def main():
    parser = build_parser()
    opts = parser.parse_args()

    configpath = Path(opts.config) if opts.config else paths.default_config_path()
    if opts.config is None:
        paths.migrate_legacy_config(configpath, verbose=opts.verbose)

    config = ConfigParser()
    config_defaults = {
        'WORKLOG': {
            'logfile': str(paths.default_logfile_path()),
            'editor': 'vim'
        }
    }

    if configpath.exists():
        if opts.verbose:
            print("Reading config file at {}".format(configpath))
        config.read(configpath)
    else:
        if opts.verbose:
            print("Created config file at {}".format(configpath))
        config.read_dict(config_defaults)
        configpath.parent.mkdir(parents=True, exist_ok=True)
        with configpath.open('w') as cf:
            config.write(cf)

    paths.migrate_legacy_logfile(config, configpath, verbose=opts.verbose)

    logpath = Path(config['WORKLOG']['logfile'])
    if not logpath.exists():
        if opts.verbose:
            print("Creating worklog file at {}".format(logpath))
        logpath.parent.mkdir(parents=True, exist_ok=True)
        logpath.touch()

    if opts.archive:
        copyfile(config['WORKLOG']['logfile'], opts.archive)
        if opts.verbose:
            print("Archived {} as {}".format(config['WORKLOG']['logfile'], opts.archive))
    if opts.edit:
        subprocess.run("{} {}".format(config['WORKLOG']['editor'], config['WORKLOG']['logfile']), shell=True)
    if opts.command in ("report", "r"):
        report(logpath, account=opts.account, begin=opts.begin, end=opts.end, interval=opts.interval)
    if not (opts.archive or opts.edit or opts.command):
        completer = HledgerCompleter(config['WORKLOG']['logfile'])
        completer.install()
        tc = Timeclock(config['WORKLOG']['logfile'])
        tc.on_log_out(lambda: report(logpath))
        tc.console()
        print("\n")


if __name__ == "__main__":
    main()
