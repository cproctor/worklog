from datetime import datetime
import signal

# Signals that quit the program without going through the console loop, e.g.
# closing the terminal window (SIGHUP) or `kill` (SIGTERM). SIGHUP doesn't
# exist on Windows.
QUIT_SIGNALS = [getattr(signal, name) for name in ('SIGTERM', 'SIGHUP') if hasattr(signal, name)]


class Timeclock:
    IN = 'i'
    OUT = 'o'
    logout_hook = None

    def __init__(self, logfile):
        self.logfile = logfile
        self.account = None
        self.description = None
        self.loggedIn = False

    def log_in(self, account, description=""):
        self.log(self.IN, account, description)
        self.loggedIn = True

    def log_out(self, run_hook=True):
        if self.loggedIn:
            self.log(self.OUT, "")
            self.loggedIn = False
        if run_hook and self.logout_hook:
            self.logout_hook()

    def on_log_out(self, fn):
        self.logout_hook = fn

    def log(self, activity, account=None, description=None):
        message = [activity, datetime.now().strftime("%Y/%m/%d %H:%M")]
        if account: message.append(account)
        if description: message.append(' ' + description)
        with open(self.logfile, 'a') as logfile:
            logfile.write(' '.join(message) + '\n')

    def _quit_on_signal(self, signum, frame):
        "Turns a quit signal into SystemExit so that console's cleanup runs"
        raise SystemExit(128 + signum)

    def console(self):
        previous_handlers = {sig: signal.signal(sig, self._quit_on_signal) for sig in QUIT_SIGNALS}
        try:
            while True:
                if self.account:
                    newAccount = input("Log in to account [{}]: ".format(self.account)).strip()
                    if newAccount:
                        self.account = newAccount
                        self.description = input("Work description: ")
                    else:
                        self.description = input("Work description [{}]: ".format(self.description)) or self.description
                else:
                    self.account = input("Log in to account: ")
                    self.description = input("Work description: ")
                self.log_in(self.account, self.description)
                input("[Enter to log out]")
                self.log_out()
        except (KeyboardInterrupt, EOFError):
            # Control + C or Control + D: a normal quit
            self.log_out()
        finally:
            # Any other way out (closed terminal, kill, an unexpected error):
            # still record the end of the open session. Skip the logout hook,
            # since there may no longer be a terminal to show a report in.
            if self.loggedIn:
                self.log_out(run_hook=False)
            for sig, handler in previous_handlers.items():
                signal.signal(sig, handler)
