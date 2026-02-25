import smtplib
from email.mime.text import MIMEText

msg = MIMEText('Test email from CrowdSense')
msg['Subject'] = 'CrowdSense Test'
msg['From'] = 'crowdsense54@gmail.com'
msg['To'] = 'durgapavank06@gmail.com'

with smtplib.SMTP_SSL('smtp.gmail.com', 465) as s:
    s.login('crowdsense54@gmail.com', 'wayjzmzrbqixqtmq')
    s.sendmail('crowdsense54@gmail.com', 'durgapavank06@gmail.com', msg.as_string())

print('Email sent successfully!')