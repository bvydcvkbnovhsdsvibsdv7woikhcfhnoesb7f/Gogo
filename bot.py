import requests
import random
import time
import threading

BOT_TOKEN = "8718246063:AAG009JPFppt_Hh_5mR975H-jDSVlRLbknQ"
BASE_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"

stats = {
    "total_reports": 0,
    "total_errors": 0,
    "last_target": None,
    "last_count": 0,
    "active": False,
    "stop_flag": False
}

def send_telegram_message(chat_id, text):
    try:
        url = f"{BASE_URL}/sendMessage"
        data = {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}
        requests.post(url, json=data, timeout=10)
        return True
    except Exception as e:
        print(f"[ERROR] send_message: {e}")
        return False

def send_reports_sync(target, count, chat_id):
    stats["active"] = True
    stats["stop_flag"] = False
    success = 0
    errors = 0

    send_telegram_message(chat_id, f"🚀 **Атака на {target}**\n📊 Всего: {count} жалоб")

    for i in range(1, count + 1):
        if stats["stop_flag"]:
            send_telegram_message(chat_id, f"⏹️ **Остановлено!**\n✅ {success}\n❌ {errors}")
            break

        try:
            r = requests.post("https://telegram.org/support", data={
                "type": "report",
                "target": target,
                "reason": random.choice(["spam", "abuse", "scam", "pornography", "violence"]),
                "text": random.choice([
                    "Массовый спам в личных сообщениях",
                    "Оскорбления и угрозы",
                    "Мошенничество и фишинг",
                    "Распространение порнографии",
                    "Призывы к насилию"
                ]),
                "email": f"user{random.randint(1000,9999)}@mail.ru"
            }, timeout=5)

            if r.status_code == 200:
                success += 1
                stats["total_reports"] += 1
            else:
                errors += 1
                stats["total_errors"] += 1
                send_telegram_message(chat_id, f"⚠️ **Ошибка #{i}**\nКод: {r.status_code}")
        except Exception as e:
            errors += 1
            stats["total_errors"] += 1
            send_telegram_message(chat_id, f"⚠️ **Ошибка #{i}**\n{str(e)[:60]}")

        if i % 5 == 0 or i == count:
            send_telegram_message(chat_id,
                f"📊 **{i}/{count}**\n✅ {success}\n❌ {errors}\n📈 {int((success/i)*100) if i > 0 else 0}%"
            )

        time.sleep(random.uniform(0.1, 0.3))

    if not stats["stop_flag"]:
        send_telegram_message(chat_id,
            f"✅ **Атака на {target} ЗАВЕРШЕНА!**\n"
            f"📊 Успешно: {success}\n❌ Ошибок: {errors}\n"
            f"📈 {int((success/(success+errors))*100) if (success+errors) > 0 else 0}%"
        )

    stats["active"] = False
    stats["stop_flag"] = False
    stats["last_target"] = target
    stats["last_count"] = count

def get_updates(offset=None):
    try:
        url = f"{BASE_URL}/getUpdates"
        params = {"timeout": 30, "offset": offset}
        r = requests.get(url, params=params, timeout=35)
        data = r.json()
        if data.get("ok"):
            return data.get("result", [])
        return []
    except Exception as e:
        print(f"[ERROR] get_updates: {e}")
        return []

def handle_command(update):
    try:
        message = update.get("message", {})
        chat_id = message.get("chat", {}).get("id")
        text = message.get("text", "")

        if not text or not chat_id:
            return

        print(f"[CMD] {text} from {chat_id}")

        if text.startswith("/start"):
            send_telegram_message(chat_id,
                "👋 **Бот для массовых жалоб**\n\n"
                "/report @username [количество] — запустить атаку\n"
                "/stop — остановить\n/status — статус\n/stats — статистика\n/help — помощь"
            )

        elif text.startswith("/report"):
            parts = text.split()
            if len(parts) < 2:
                send_telegram_message(chat_id, "❌ Укажи username.\nПример: /report @durov 200")
                return

            target = parts[1]
            if not target.startswith("@"):
                target = "@" + target

            count = 100
            if len(parts) > 2:
                try:
                    count = int(parts[2])
                except:
                    pass

            if stats["active"]:
                send_telegram_message(chat_id, "⚠️ Атака уже идёт! Используй /stop")
                return

            send_telegram_message(chat_id, f"🚀 **Атака на {target} запущена!**\n📊 Жалоб: {count}")
            thread = threading.Thread(target=send_reports_sync, args=(target, count, chat_id), daemon=True)
            thread.start()

        elif text.startswith("/stop"):
            if not stats["active"]:
                send_telegram_message(chat_id, "⚠️ Нет активной атаки.")
            else:
                stats["stop_flag"] = True
                send_telegram_message(chat_id, "⏹️ Останавливаем...")

        elif text.startswith("/status"):
            if stats["active"]:
                send_telegram_message(chat_id, f"⚔️ **Атака идёт**\n🎯 {stats['last_target']}")
            else:
                send_telegram_message(chat_id, f"💤 **Ожидание**\n🎯 {stats['last_target']}\n📦 {stats['last_count']} жалоб")

        elif text.startswith("/stats"):
            send_telegram_message(chat_id,
                f"📊 **СТАТИСТИКА**\n"
                f"📤 Всего жалоб: {stats['total_reports']}\n"
                f"❌ Ошибок: {stats['total_errors']}\n"
                f"🎯 Цель: {stats['last_target']}\n"
                f"📦 Жалоб: {stats['last_count']}"
            )

        elif text.startswith("/help"):
            send_telegram_message(chat_id,
                "📖 **ПОМОЩЬ**\n\n"
                "/report @username [количество] — запустить атаку\n"
                "/stop — остановить\n/status — статус\n/stats — статистика\n/help — помощь"
            )
        else:
            send_telegram_message(chat_id, "❌ Неизвестная команда. Используй /help")

    except Exception as e:
        print(f"[ERROR] handle_command: {e}")

def main():
    print("[ROCKET] Бот запущен! (исправленная версия)")
    offset = None
    while True:
        try:
            updates = get_updates(offset)
            for update in updates:
                offset = update["update_id"] + 1
                handle_command(update)
        except Exception as e:
            print(f"[ERROR] main: {e}")
        time.sleep(1)

if __name__ == "__main__":
    main()
