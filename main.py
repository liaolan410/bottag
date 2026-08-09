import os
from flask import Flask
from threading import Thread
import discord
from discord.ext import commands, tasks

# ==========================================
# 1. ระบบ Web Server ป้องกัน Render หลับ (Keep Alive)
# ==========================================
app = Flask('')

@app.route('/')
def home():
    return "Bot is running online 24/7!"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.daemon = True
    t.start()

# ==========================================
# 2. ตั้งค่า Discord Bot Intents
# ==========================================
intents = discord.Intents.default()
intents.members = True          # สิทธิ์ดึงรายชื่อสมาชิก
intents.message_content = True  # สิทธิ์อ่านคำสั่ง
intents.presences = True        # สิทธิ์ตรวจจับการเปลี่ยนแปลงโปรไฟล์/สถานะ

bot = commands.Bot(command_prefix="!", intents=intents)

# ดึงค่าจาก Environment Variables บน Render
TOKEN = os.environ.get("DISCORD_TOKEN")
ROLE_ID_RAW = os.environ.get("ROLE_ID")
ROLE_ID = int(ROLE_ID_RAW) if ROLE_ID_RAW and ROLE_ID_RAW.isdigit() else 0
TAG = os.environ.get("BOT_TAG", "502")

# ==========================================
# 3. ระบบตรวจจับ Clan Tag และมอบยศ
# ==========================================
@bot.event
async def on_ready():
    print(f"🤖 บอท {bot.user} ออนไลน์แล้ว!")
    print(f"📌 กำลังตรวจจับ Clan Tag: {TAG}")
    if not check_tag_loop.is_running():
        check_tag_loop.start()

# ตรวจจับทันทีเมื่อมีการอัปเดตโปรไฟล์/ตั้งค่าแท็ก
@bot.event
async def on_member_update(before, after):
    await check_member_clan(after)

# ตรวจจับเมื่อสมาชิกใหม่กดเข้าร่วมเซิร์ฟเวอร์
@bot.event
async def on_member_join(member):
    await check_member_clan(member)

# สแกนสมาชิกทุกคนอัตโนมัติทุกๆ 15 วินาที
@tasks.loop(seconds=15)
async def check_tag_loop():
    for guild in bot.guilds:
        for member in guild.members:
            if not member.bot:
                await check_member_clan(member)

@check_tag_loop.before_loop
async def before_check():
    await bot.wait_until_ready()

# ฟังก์ชันเช็ก Discord Clan Tag
async def check_member_clan(member):
    if member.bot:
        return
    
    role = member.guild.get_role(ROLE_ID)
    if not role:
        return

    has_clan_tag = False

    # 1. เช็กระบบ Discord Clan / Primary Guild (ป้ายแท็กแก๊ง)
    primary_guild = getattr(member, "primary_guild", None)
    if primary_guild:
        clan_identity = getattr(primary_guild, "identity", None) or primary_guild
        tag_val = getattr(clan_identity, "tag", str(clan_identity))
        if TAG.lower() in str(tag_val).lower():
            has_clan_tag = True

    # 2. สำรอง: เช็กแท็กตัวอักษรทั่วไปในชื่อโปรไฟล์
    if not has_clan_tag:
        disp_name = member.display_name or ""
        glob_name = member.global_name or ""
        user_name = member.name or ""
        if (TAG in disp_name) or (TAG in glob_name) or (TAG in user_name):
            has_clan_tag = True

    has_role = role in member.roles

    try:
        # ถ้าติด Clan Tag แต่ยังไม่มียศ -> แจกยศ
        if has_clan_tag and not has_role:
            await member.add_roles(role)
            print(f"✅ แจกยศ {role.name} ให้ {member.name} (พบ Clan Tag)")
        # ถ้าถอด Clan Tag ออก แต่มียศอยู่ -> ปลดยศ
        elif not has_clan_tag and has_role:
            await member.remove_roles(role)
            print(f"❌ ปลดยศ {role.name} ออกจาก {member.name} (ไม่พบ Clan Tag)")
    except discord.Forbidden:
        print(f"⚠️ ERROR: บอทไม่มีสิทธิ์จัดการยศ {role.name} (กรุณาลากยศบอทไปไว้เหนือยศที่จะแจก)")
    except Exception as e:
        pass

# ==========================================
# 4. คำสั่งสำหรับเจ้าของบอท
# ==========================================
@bot.command(name="status")
@commands.is_owner()
async def check_status(ctx):
    await ctx.send(f"🟢 **ระบบตรวจจับ Clan Tag ทำงานปกติ!** แท็กปัจจุบัน: `{TAG}`")

@bot.command(name="settag")
@commands.is_owner()
async def set_tag(ctx, new_tag: str):
    global TAG
    TAG = new_tag
    await ctx.send(f"⚙️ เปลี่ยนแท็ก Clan ที่ตรวจจับเป็น: `{TAG}` เรียบร้อยแล้ว")

# ==========================================
# 5. เริ่มต้นการทำงาน
# ==========================================
if __name__ == "__main__":
    keep_alive()
    if TOKEN:
        bot.run(TOKEN)
    else:
        print("❌ ERROR: กรุณากำหนด DISCORD_TOKEN")
