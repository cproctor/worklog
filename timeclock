#!/usr/local/bin/python3

# A script providing an interface to the timeclock

from datetime import datetime

class Timeclock:
    IN = 'i'
    OUT = 'o'

    def __init__(self, logfile):
        self.logfile = logfile

    def log_in(self, account, description=""):
        self.log(self.IN, account, description)

    def log_out(self):
        self.log(self.OUT, "")

    def log(self, activity, account=None, description=None):
        message = [activity, datetime.now().strftime("%Y/%m/%d %H:%M")]
        if account: message.append(account)
        if description: message.append(' ' + description)
        with open(self.logfile, 'a') as logfile:
            logfile.write(' '.join(message) + '\n')

if __name__ == "__main__":
    tc = Timeclock("worklog.timeclock")
    logged_in = False
    try:
        while True:
            account = input("Log in to account: ")
            description = input("Work description: ")
            tc.log_in(account, description)
            logged_in = True
            input("[Enter to log out]")
            tc.log_out()
            logged_in = False
    except KeyboardInterrupt:
        if logged_in:
            tc.log_out()
