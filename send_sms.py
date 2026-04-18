"""
pip install twilio
"""

from twilio.rest import Client
from config import ACCOUNT_SID, AUTH_TOKEN, FROM_NUMBER


def send_text(to: str, body: str) -> str:
    client = Client(ACCOUNT_SID, AUTH_TOKEN)
    message = client.messages.create(to=to, from_=FROM_NUMBER, body=body)
    return message.sid


if __name__ == "__main__":
    to_number = input("Recipient phone number (e.g. +12125551234): ").strip()
    message   = input("Message: ").strip()
    sid = send_text(to_number, message)
    print(f"Sent! SID: {sid}")
