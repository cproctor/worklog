import os
from pathlib import Path

APP_NAME = "worklog"
LEGACY_DIR = Path.home() / ".worklog"


def config_home():
    base = os.environ.get("XDG_CONFIG_HOME")
    return Path(base) if base else Path.home() / ".config"


def data_home():
    base = os.environ.get("XDG_DATA_HOME")
    return Path(base) if base else Path.home() / ".local" / "share"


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


def migrate_legacy_logfile(config, config_path, verbose=False):
    "One-time move of ~/.worklog/worklog.timeclock to the XDG data location"
    legacy_logfile = LEGACY_DIR / "worklog.timeclock"
    current_logfile = Path(config['WORKLOG']['logfile'])
    if current_logfile != legacy_logfile or not legacy_logfile.exists():
        return
    new_logfile = default_logfile_path()
    if new_logfile.exists():
        return
    new_logfile.parent.mkdir(parents=True, exist_ok=True)
    legacy_logfile.rename(new_logfile)
    config['WORKLOG']['logfile'] = str(new_logfile)
    with config_path.open('w') as cf:
        config.write(cf)
    if verbose:
        print("Migrated worklog data from {} to {}".format(legacy_logfile, new_logfile))
