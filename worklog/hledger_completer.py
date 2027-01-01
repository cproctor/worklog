import readline
import subprocess

# Based on https://stackoverflow.com/questions/7821661/how-to-code-autocompletion-in-python

class HledgerCompleter():

    def __init__(self, logfile):
        self.logfile = logfile
        self.load_options()

    def load_options(self):
        "Queries hledger for the names of accounts"
        try:
            result = subprocess.run(['hledger', 'accounts', '-f', str(self.logfile)],
                                    capture_output=True, text=True)
        except FileNotFoundError:  # hledger is not installed
            self.options = []
            return
        if result.returncode != 0:
            self.options = []
            return
        self.options = [account for account in result.stdout.splitlines()
                        if ':' in account]  # Excludes top-level accounts

    def complete(self, text, state):
        if state == 0:  # on first trigger, build possible matches
            if text:  # cache matches (entries that start with entered text)
                self.matches = [s for s in self.options if s and s.startswith(text)]
            else:  # no text entered, all matches possible
                self.matches = self.options[:]

        # return match indexed by state
        try:
            return self.matches[state]
        except IndexError:
            return None

    def install(self):
        "Wires this completer up to readline: tab completes, double-tab lists options"
        readline.set_completer(self.complete)
        readline.set_completer_delims('\t\n`~!@#$%^&*()=+[{]}\\|;\'",<>/?')
        readline.parse_and_bind('set editing-mode vi')
        # macOS ships libedit, not GNU readline; "tab: complete" is GNU syntax
        # and is silently ignored under libedit, so tab does nothing there.
        if 'libedit' in (readline.__doc__ or ''):
            readline.parse_and_bind('bind ^I rl_complete')
        else:
            readline.parse_and_bind('tab: complete')
