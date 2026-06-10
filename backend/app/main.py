from linebot import LineBotApi
from linebot.models import FlexSendMessage
from models import Job
import requests

CHANNEL_ACCESS_TOKEN = "Y3iv2Tz5PVZMYiTCyEn8uDOLVuTHv777tWBPFFL54jLjzT4AxxAz5zf1Ve9VKzAuol2cUlXPCgK6+ncO2PmNKXr0NKYjBh0Mv04eWqXciDKHe2yeNrEZZMmxkvcllRQakg3X2Jhz5PNDVY/wOGqdQAdB04t89/1O/w1cDnyilFU="

line_bot_api = LineBotApi(CHANNEL_ACCESS_TOKEN)


def send_line_flex(user_id, flex_message):
  headers = {
    "Authorization": f"Bearer {CHANNEL_ACCESS_TOKEN}",
    "Content-Type": "application/json"
  }

  payload = {
    "to": user_id,
    "messages": [
      {
        "type": "flex",
        "altText": "New Dispatch",
        "contents": flex_message
      }
    ]
  }

  r = requests.post(
    "https://api.line.me/v2/bot/message/push",
    headers=headers,
    json=payload
  )

  print(r.status_code)
  print(r.text)



if __name__ == "__main__":
  line_user_id = "Ua8c4b6b232b323eca7828144faf7e738"
  job = Job(
    id=1,
    job_number="202606090001",
    customer_name="Derive",
    pickup_location="Pak Kret",
    delivery_location="Charansanitwong Rd.",
    status="Pending",
    assigned_driver="TR"
  )

  flex = {
    "type": "bubble",
    "body": {
      "type": "box",
      "layout": "vertical",
      "contents": [
        {
          "type": "text",
          "text": f"Job {job.job_number}",
          "weight": "bold",
          "size": "xl"
        },
        {
          "type": "text",
          "text": job.customer_name
        },
        {
          "type": "text",
          "text": job.pickup_location
        },
        {
          "type": "text",
          "text": job.delivery_location
        }
      ]
    },
    "footer": {
      "type": "box",
      "layout": "horizontal",
      "contents": [
        {
          "type": "button",
          "style": "primary",
          "action": {
            "type": "postback",
            "label": "Accept",
            "data": f"action=accept&dispatch_id={job.id}"
          }
        },
        {
          "type": "button",
          "style": "secondary",
          "action": {
            "type": "postback",
            "label": "Reject",
            "data": f"action=reject&dispatch_id={job.id}"
          }
        }
      ]
    }
  }

  send_line_flex(line_user_id, flex)