import os
import requests
import json
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

ZULIP_URL = os.getenv("ZULIP_URL")
ZULIP_EMAIL = os.getenv("ZULIP_EMAIL")
ZULIP_API_KEY = os.getenv("ZULIP_API_KEY")

auth = (ZULIP_EMAIL, ZULIP_API_KEY)

response_subs = requests.get(f"{ZULIP_URL}/api/v1/users/me/subscriptions", auth=auth)
subscriptions = response_subs.json()

subscribed_streams = subscriptions.get("subscriptions", [])
if not subscribed_streams:
    print("Нет подписанных каналов")
    exit()

one_day_ago = int((datetime.now() - timedelta(days=1)).timestamp())
all_messages = []

for stream in subscribed_streams:
    stream_name = stream["name"]
    stream_messages = []
    anchor = "newest"
    found_oldest = False

    while not found_oldest:
        narrow = [{"operator": "channel", "operand": stream_name}]
        params = {
            "anchor": anchor,
            "num_before": 100,
            "num_after": 0,
            "narrow": json.dumps(narrow)
        }

        try:
            response = requests.get(f"{ZULIP_URL}/api/v1/messages", auth=auth, params=params)
            if response.status_code != 200:
                print(f"Ошибка {response.status_code} для канала {stream_name}")
                break

            data = response.json()
            messages = data.get("messages", [])
            found_oldest = data.get("found_oldest", False)

            if not messages:
                break

            filtered = [msg for msg in messages if msg["timestamp"] >= one_day_ago]
            stream_messages.extend(filtered)

            if len(messages) < 1000:
                break

            oldest_in_batch = messages[-1]
            if oldest_in_batch["timestamp"] < one_day_ago:
                break

            anchor = oldest_in_batch["id"]

        except Exception as e:
            print(f"Ошибка при обработке канала {stream_name}: {e}")
            break

    all_messages.extend(stream_messages)
    print(f"Канал '{stream_name}': получено {len(stream_messages)} сообщений за день")

messages_by_user = {}
for msg in all_messages:
    sender_id = msg["sender_id"]
    if sender_id not in messages_by_user:
        messages_by_user[sender_id] = {
            "email": msg["sender_email"],
            "full_name": msg["sender_full_name"],
            "messages": []
        }
    messages_by_user[sender_id]["messages"].append(msg)

with open("messages_by_user.json", "w", encoding="utf-8") as f:
    json.dump(messages_by_user, f, indent=2, ensure_ascii=False)

print(f"\nСохранено сообщений: {len(all_messages)}")
print(f"Количество отправителей: {len(messages_by_user)}")