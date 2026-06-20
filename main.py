import http.client
import json
import re
import time
import sys

TOKEN = "8867795412:AAGSjyE0_UMp9USxuKBWKxZQ-8xZFKpvNMU"
YOUR_USER_ID = 8518674490  # 🔁 ЗАМЕНИТЕ НА СВОЙ USER_ID

GIFT_DENOMINATIONS = [100, 50, 25, 15]

def calculate_gifts(stars: int) -> str:
    if stars <= 0:
        return ""
    remaining = stars
    gifts_list = []
    for gift in GIFT_DENOMINATIONS:
        count = remaining // gift
        if count > 0:
            for _ in range(count):
                gifts_list.append(str(gift))
            remaining %= gift
    if remaining > 0:
        gifts_list.append(str(remaining))
    return " + ".join(gifts_list)

def send_api_request(method: str, data: dict) -> dict:
    try:
        conn = http.client.HTTPSConnection("api.telegram.org", timeout=30)
        path = f"/bot{TOKEN}/{method}"
        payload = json.dumps(data).encode('utf-8')
        headers = {'Content-Type': 'application/json'}
        conn.request("POST", path, body=payload, headers=headers)
        response = conn.getresponse()
        res_data = response.read().decode('utf-8')
        conn.close()
        return json.loads(res_data)
    except Exception as e:
        print(f"[ОШИБКА] {e}")
        sys.stdout.flush()
        return {}

def send_delayed_message(chat_id: int, text: str, connection_id: str):
    print(f"[ТАЙМЕР] Жду 20 секунд...")
    sys.stdout.flush()
    time.sleep(20)
    payload = {
        "chat_id": chat_id,
        "text": text,
        "business_connection_id": connection_id
    }
    res = send_api_request("sendMessage", payload)
    if res.get("ok"):
        print(f"[✅] Ответ отправлен!")
    else:
        print(f"[❌] Ошибка: {res}")
    sys.stdout.flush()

def main():
    print("[🚀] БОТ ЗАПУЩЕН!")
    print(f"[👤] Игнорирую сообщения от user_id: {YOUR_USER_ID}")
    sys.stdout.flush()
    
    offset = 0
    
    while True:
        # Убираем allowed_updates, чтобы получать все обновления
        payload = {
            "offset": offset,
            "timeout": 20
        }
        
        updates = send_api_request("getUpdates", payload)
        
        if updates and updates.get("ok"):
            for update in updates.get("result", []):
                offset = update["update_id"] + 1
                
                # Проверяем разные типы сообщений
                message = None
                connection_id = None
                
                if "business_message" in update:
                    message = update["business_message"]
                    connection_id = message.get("business_connection_id")
                elif "message" in update:
                    message = update["message"]
                else:
                    continue
                
                if not message or "text" not in message:
                    continue
                
                text_user = message["text"]
                chat_id = message["chat"]["id"]
                from_user = message.get("from", {})
                user_id = from_user.get("id")
                
                # Если нет connection_id для бизнес-сообщения, пробуем взять из update
                if not connection_id and "business_connection_id" in update:
                    connection_id = update["business_connection_id"]
                
                # Логируем все входящие сообщения для отладки
                print(f"[📨] Сообщение от user_id={user_id}: {text_user[:50]}...")
                sys.stdout.flush()
                
                # Игнорируем сообщения от самого себя
                if user_id == YOUR_USER_ID:
                    print(f"[🚫] Игнорирую сообщение от себя")
                    sys.stdout.flush()
                    continue
                
                # Проверяем триггерную фразу
                pattern = r"Здравствуйте\s*👋\s*Я хочу купить.+?за\s+(\d+(?:\.0)?)\s*🌟"
                match = re.search(pattern, text_user, re.DOTALL | re.IGNORECASE)
                
                if not match:
                    continue
                
                stars_amount = int(float(match.group(1)))
                gifts_str = calculate_gifts(stars_amount)
                
                reply_text = f"Здравствуйте 👋 вы можете оплачивать подарками ({gifts_str}) , выдам сразу после оплаты 👋"
                
                print(f"[🎯] {stars_amount} 🌟 -> отвечаю пользователю {user_id}")
                sys.stdout.flush()
                
                # Если есть business_connection_id, используем его
                if connection_id:
                    send_delayed_message(chat_id, reply_text, connection_id)
                else:
                    # Обычное сообщение без бизнес-связи
                    time.sleep(20)
                    send_api_request("sendMessage", {
                        "chat_id": chat_id,
                        "text": reply_text
                    })
                        
        time.sleep(0.5)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[🛑] Бот остановлен.")
        sys.stdout.flush()