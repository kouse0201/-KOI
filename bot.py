import discord
from discord.ext import tasks
import gspread
import os
import json
from oauth2client.service_account import ServiceAccountCredentials

# ===== 設定 =====
TOKEN = os.getenv("TOKEN")
SPREADSHEET_NAME = "KOI/請求"

IGNORE_SHEETS = ["管理"]

# ===== Google認証（環境変数対応）=====
scope = [
    "https://spreadsheets.google.com/feeds",
    "https://www.googleapis.com/auth/drive"
]

def get_gspread_client():
    try:
        # Railway用：環境変数にJSONそのまま入れる
        creds_json = os.getenv("GOOGLE_CREDENTIALS")

        if not creds_json:
            raise Exception("GOOGLE_CREDENTIALS が未設定")

        creds_dict = json.loads(creds_json)
        creds = ServiceAccountCredentials.from_json_keyfile_dict(creds_dict, scope)
        return gspread.authorize(creds)

    except Exception as e:
        print("Google認証エラー:", e)
        return None


client_g = get_gspread_client()

# ===== Discord =====
intents = discord.Intents.default()
bot = discord.Client(intents=intents)

# ===== 出勤チェック =====
def check_attendance():
    try:
        if client_g is None:
            print("Googleクライアント未初期化")
            return None

        sheet = client_g.open(SPREADSHEET_NAME)
        worksheets = sheet.worksheets()

        count = 0

        for ws in worksheets:
            if ws.title in IGNORE_SHEETS:
                continue

            try:
                value = ws.acell("I1").value
                print(f"{ws.title} I1:", value)

                if value and value.strip() == "出勤":
                    count += 1

            except Exception as e:
                print(f"{ws.title} 読み取りエラー:", e)

        return count

    except Exception as e:
        print("スプシ取得エラー:", e)
        return None


# ===== 起動時 =====
@bot.event
async def on_ready():
    print("======== BOT起動成功 ========")
    print("ログインBOT:", bot.user)

    if not update_status.is_running():
        update_status.start()


# ===== ステータス更新 =====
@tasks.loop(seconds=15)
async def update_status():
    print("---- 更新処理開始 ----")

    count = check_attendance()

    if count is None:
        print("スプシ取得失敗")
        return

    print(f"出勤人数: {count}")

    try:
        if count > 0:
            await bot.change_presence(
                status=discord.Status.online,
                activity=discord.Game(name=f"開店中 ({count}人)")
            )
        else:
            await bot.change_presence(
                status=discord.Status.idle,
                activity=discord.Game(name="閉店中 (0人)")
            )

        print("最終ステータス反映OK")

    except Exception as e:
        print("ステータス更新エラー:", e)


# ===== 起動 =====
if TOKEN is None:
    print("TOKENが設定されていません")
else:
    bot.run(TOKEN)