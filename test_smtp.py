import smtplib
import ssl
import config

host = config.SMTP_HOST
user = config.SENDER_EMAIL.split("@")[0]
password = config.SENDER_PASSWORD

print(f"HOST: {host}")
print(f"USER: {user}")
print(f"PASS: {password}")

print("\n=== PORT 465 (SSL) ===")
try:
    context = ssl.create_default_context()
    with smtplib.SMTP_SSL(host, 465, context=context) as server:
        server.login(user, password)
        print("  [성공] 로그인 완료")
except Exception as e:
    print(f"  [실패] {e}")

print("\n=== PORT 587 (STARTTLS) ===")
try:
    with smtplib.SMTP(host, 587) as server:
        server.ehlo()
        server.starttls()
        server.login(user, password)
        print("  [성공] 로그인 완료")
except Exception as e:
    print(f"  [실패] {e}")
