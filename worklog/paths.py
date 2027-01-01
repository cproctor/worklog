import os
from pathlib import Path

APP_NAME = "worklog"
LEGACY_DIR = Path.home() / ".worklog"


def xdg_dir(var, fallback):
    "Reads an XDG base directory variable; per the spec, unset, empty, or relative values are ignored"
    base = os.environ.get(var)
    if base and Path(base).is_absolute():
        return Path(base)
    return fallback


def config_home():
    return xdg_dir("XDG_CONFIG_HOME", Path.home() / ".config")


def data_home():
    return xdg_dir("XDG_DATA_HOME", Path.home() / ".local" / "share")


def expand(path):
    "Expands a leading ~ in a user-supplied path"
    return Path(path).expanduser()


def default_editor():
    "The editor to use when none is configured: $VISUAL, then $EDITOR, then vim"
    return os.environ.get("VISUAL") or os.environ.get("EDITOR") or "vim"


def default_config_path():
    return config_home() / APP_NAME / "config"


def default_logfile_path():
    return data_home() / APP_NAME / "worklog.timeclock"


def migrate_legacy_config(config_path, verbose=False):
    "One-time move of ~/.worklog/worklog.config to the XDG config location"
    legacy_config = LEGACY_DIR / "worklog.config"
    if config_path.exists() or not legacy_config.exists():
        return
    config_path.parent.mkdir(parents=True, exist_ok=True)
    legacy_config.rename(config_path)
    if verbose:
        print("Migrated config file from {} to {}".format(legacy_config, config_path))


def migrate_legacy_logfile(config, config_path, logfile, verbose=False):
    """One-time move of ~/.worklog/worklog.timeclock to the XDG data location.
    Returns the path of the logfile to use."""
    legacy_logfile = LEGACY_DIR / "worklog.timeclock"
    if logfile != legacy_logfile or not legacy_logfile.exists():
        return logfile
    new_logfile = default_logfile_path()
    if new_logfile.exists():
        return logfile
    new_logfile.parent.mkdir(parents=True, exist_ok=True)
    legacy_logfile.rename(new_logfile)
    if not config.has_section('WORKLOG'):
        config.add_section('WORKLOG')
    config['WORKLOG']['logfile'] = str(new_logfile)
    with config_path.open('w') as cf:
        config.write(cf)
    if verbose:
        print("Migrated worklog data from {} to {}".format(legacy_logfile, new_logfile))
    return new_logfile
