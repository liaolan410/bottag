import os
import threading
from flask import Flask
import discord
from discord.ext import commands

# ==========================================
# 1. ระบบ WEB SERVER (สำหรับรันบน Render)
# ==========================================
app = Flask('')

@app.route('/')
def home():
    return "Bot is alive and running!"

def run_web_server():
    # Render จะส่งพอร์ตมาทาง Environment Variable (ค่าเริ่มต้น 8080)
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = threading.Thread(target=run_web_server)
    t.daemon = True
    t.start()


# ==========================================
# 2. ตั้งค่า DISCORD BOT
# ==========================================
intents = discord.Intents.default()
intents.members = True          # ต้องเปิด Server Members Intent ใน Developer Portal
intents.message_content = True  # สำหรับอ่านคำสั่งบอท

bot = commands.Bot(command_prefix="!", intents=intents)

# ดึงข้อมูลจาก Environment Variables บน Render
# (หากรันในคอมตัวเอง สามารถแก้ตัวเลข/ข้อความในอัญประกาศหลังคอมมาได้เลย)
TAG = os.environ.get("BOT_TAG", "[MYTAG]")
ROLE_ID = int(os.environ.get("ROLE_ID", "1535910520148856872"))
TOKEN = os.environ.get("DISCORD_TOKEN", "YOUR_BOT_TOKEN_HERE")


# ==========================================
# 3. EVENTS & COMMANDS (ระบบหลักของบอท)
# ==========================================
@bot.event
async def on_ready():
    print(f"✅ บอทเชื่อมต่อสำเร็จในชื่อ: {bot.user}")


# ตรวจจับการเปลี่ยนชื่อเพื่อแจก/ปลดยศอัตโนมัติ
@bot.event
async def on_member_update(before, after):
    if before.display_name != after.display_name:
        guild = after.guild
        role = guild.get_role(ROLE_ID)

        if not role:
            print(f"⚠️ ไม่พบยศ ID: {ROLE_ID} ในเซิร์ฟเวอร์")
            return

        has_tag = TAG.lower() in after.display_name.lower()
        has_role = role in after.roles

        try:
            # เงื่อนไขที่ 1: มีแท็ก แต่ยังไม่มียศ -> เพิ่มยศ
            if has_tag and not has_role:
                await after.add_roles(role)
                print(f"[+] เพิ่มยศ '{role.name}' ให้กับ {after.display_name}")

            # เงื่อนไขที่ 2: ไม่มีแท็ก แต่ดันมียศ -> ปลดยศออก
            elif not has_tag and has_role:
                await after.remove_roles(role)
                print(f"[-] ปลดยศ '{role.name}' ออกจาก {after.display_name}")

        except discord.Forbidden:
            print("❌ ERROR: บอทไม่มีสิทธิ์จัดการยศนี้ (ให้ย้ายยศของบอทไปไว้เหนือยศที่จะแจก)")
        except discord.HTTPException as e:
            print(f"❌ ERROR: เกิดข้อผิดพลาดทาง HTTP: {e}")


# คำสั่งสำหรับเจ้าของบอทเท่านั้น
@bot.command(name="status")
@commands.is_owner()
async def check_status(ctx):
    await ctx.send(f"🟢 ระบบทำงานปกติ! กำลังตรวจจับแท็ก: `{TAG}`")


@bot.command(name="settag")
@commands.is_owner()
async def set_tag(ctx, new_tag: str):
    global TAG
    TAG = new_tag
    await ctx.send(f"⚙️ เปลี่ยนแท็กที่ตรวจจับเป็น: `{TAG}` เรียบร้อยแล้ว")


# ดักจับกรณีมีคนอื่นมาใช้คำสั่งของเจ้าของบอท
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.NotOwner):
        await ctx.send("❌ คำสั่งนี้อนุญาตให้ใช้ได้เฉพาะ **เจ้าของบอท** เท่านั้น!")
    else:
        raise error


# ==========================================
# 4. เริ่มต้นทำงาน
# ==========================================
if __name__ == "__main__":
    keep_alive()  # เปิด Web Server ไม่ให้ Render ปิดแอป
    if TOKEN and TOKEN != "YOUR_BOT_TOKEN_HERE":
        bot.run(TOKEN)
    else:
        print("❌ ERROR: กรุณาใส่ DISCORD_TOKEN ให้ถูกต้อง")
