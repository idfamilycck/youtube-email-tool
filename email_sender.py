import smtplib
import ssl
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import config
import database


def send_email(to_address, subject, body):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = config.SENDER_EMAIL
    msg["To"] = to_address
    msg.attach(MIMEText(body, "plain", "utf-8"))

    # 네이버 SMTP는 아이디만 사용 (@ 앞부분)
    login_id = config.SENDER_EMAIL.split("@")[0] if "naver.com" in config.SMTP_HOST else config.SENDER_EMAIL

    context = ssl.create_default_context()
    try:
        with smtplib.SMTP_SSL(config.SMTP_HOST, config.SMTP_PORT, context=context) as server:
            server.login(login_id, config.SENDER_PASSWORD)
            server.sendmail(config.SENDER_EMAIL, to_address, msg.as_string())
        return True
    except Exception as e:
        print(f"  [오류] {to_address} 발송 실패: {e}")
        return False


def send_all_pending(subject, body):
    config.validate()
    channels = database.get_pending_channels()

    if not channels:
        print("[발송] 발송 대기 중인 채널이 없습니다.")
        return

    print(f"[발송] 총 {len(channels)}개 채널에 이메일 발송 시작\n")
    success = 0
    fail = 0

    for ch in channels:
        ok = send_email(ch["email"], subject, body)
        if ok:
            database.update_status(ch["channel_id"], "sent")
            print(f"  [완료] 발송 완료: {ch['name']} -> {ch['email']}")
            success += 1
        else:
            database.update_status(ch["channel_id"], "failed")
            fail += 1

    print(f"\n[완료] 성공 {success}개 / 실패 {fail}개")
