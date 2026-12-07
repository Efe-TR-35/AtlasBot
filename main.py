import os
import time
import random
from datetime import datetime, timedelta
import discord
from discord import app_commands
from discord.ext import commands
from flask import Flask
from threading import Thread

# 1. Flask Web Sunucusu (Render keep-alive)
app = Flask('')

@app.route('/')
def home():
    return "AtlasBot aktif ve çalışıyor!"

def run():
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run)
    t.daemon = True
    t.start()

# Bot Ayarları ve İzinler
intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

# Hafıza Verileri
kufur_sayaci = {}      
engelliler = {}        
spam_takip = {}        
aktif_kanallar = {}    

# Geliştirilmiş ve Artırılmış Küfür / Hakaret Filtresi
KUFURLER = [
    "küfür1", "küfür2", "aq", "amk", "sg", "oç", "piç", "yavşak", "mal", "salak", 
    "gerizekalı", "orospu", "amank", "sik", "anan", "amina", "oc", "orosbu", 
    "sie", "orospo", "aptal", "amına", "göt", "amcik", "sikik", "kahpe"
]

# Sunucu Rolleri
SUNUCU_ROLLERI = [
    ("Admin", discord.Color.red()),
    ("Mod", discord.Color.blue()),
    ("Alt Mod", discord.Color.green()),
    ("Rehber Mod", discord.Color.purple()),
    ("YouTuber / Yayıncı", discord.Color.dark_red()),
    ("Geliştirici / Yazılımcı", discord.Color.blurple()),
    ("Minecraft Oyuncusu", discord.Color.teal()),
    ("Botlar", discord.Color.light_grey()),
    ("VIP / Sponsor", discord.Color.magenta()),
    ("Üye", discord.Color.default()),
    ("Kayıtsız", discord.Color.dark_grey())
]

# Detaylı Zengin Sunucu Şablonu
SUNUCU_SABLONU = [
    ("📌 BİLGİLENDİRME", [
        ("text", "kurallar"),
        ("text", "duyurular"),
        ("text", "gelen-giden")
    ]),
    ("🎬 İÇERİK & YAYIN", [
        ("text", "video-duyuru"),
        ("text", "canli-yayin"),
        ("text", "video-fikirleri"),
        ("text", "chat-ve-fan")
    ]),
    ("💬 GENEL TOPLULUK", [
        ("text", "sohbet"),
        ("text", "bot-komut"),
        ("text", "gorsel-paylasim"),
        ("text", "ship-odasi")
    ]),
    ("🛡️ YÖNETİM", [
        ("text", "yetkili-chat"),
        ("text", "mod-log"),
        ("text", "bot-log")
    ]),
    ("🔊 SES KANALLARI", [
        ("voice", "Yayin Ekibi"),
        ("voice", "Sohbet 1"),
        ("voice", "Sohbet 2"),
        ("voice", "Yetkili Odasi"),
        ("voice", "AFK")
    ]),
    ("🎟️ DESTEK", [
        ("text", "destek-kurallari"),
        ("text", "destek-talebi")
    ]),
    ("🎭 ROL SEÇİMİ", [
        ("text", "rol-bilgi")
    ])
]

# Log Gönderme Fonksiyonu
async def log_gonder(guild: discord.Guild, baslik: str, aciklama: str, renk: discord.Color = discord.Color.blue()):
    log_kanali = discord.utils.get(guild.text_channels, name="mod-log")
    if log_kanali:
        embed = discord.Embed(title=baslik, description=aciklama, color=renk, timestamp=discord.utils.utcnow())
        try:
            await log_kanali.send(embed=embed)
        except Exception:
            pass

# Yetki Kontrolü
def yonetici_veya_yetkili():
    async def predicate(interaction: discord.Interaction):
        if interaction.user.guild_permissions.administrator:
            return True
        izinli_roller = ["Admin", "Mod"]
        if any(rol.name in izinli_roller for rol in interaction.user.roles):
            return True
        raise app_commands.CheckFailure("Bu komutu kullanmak için Admin veya Mod rolüne sahip olmalısın!")
    return app_commands.check(predicate)

@bot.event
async def on_ready():
    print(f"{bot.user} aktif ve kanallar taranıyor!")
    await bot.change_presence(activity=discord.Activity(type=discord.ActivityType.playing, name="/a help | AtlasBot v3.0"))
    
    for guild in bot.guilds:
        aktif_kanallar[guild.id] = {ch.id for ch in guild.text_channels}
        print(f"[{guild.name}] sunucusundaki {len(aktif_kanallar[guild.id])} kanal tarandı.")

    try:
        synced = await bot.tree.sync()
        print(f"{len(synced)} komut senkronize edildi.")
    except Exception as e:
        print(f"Hata: {e}")

@bot.event
async def on_member_join(member):
    kanal = discord.utils.find(lambda c: "gelen-giden" in c.name, member.guild.text_channels)
    if kanal:
        await kanal.send(f"📥 **Hoş geldin {member.mention}!** Sunucumuza katıldın. Seninle birlikte **{member.guild.member_count}** kişiyiz!")

@bot.event
async def on_member_remove(member):
    kanal = discord.utils.find(lambda c: "gelen-giden" in c.name, member.guild.text_channels)
    if kanal:
        await kanal.send(f"📤 **{member.name}** aramızdan ayrıldı. Kalan üye: **{member.guild.member_count}**")

@bot.event
async def on_message_delete(message):
    if message.author.bot or not message.guild:
        return
    log_icerik = f"**Kanal:** {message.channel.mention}\n**Yazan:** {message.author.mention}\n**Silinen Mesaj:** {message.content or '[Medya/Dosya]'}"
    await log_gonder(message.guild, "🗑️ Mesaj Silindi", log_icerik, discord.Color.light_gray())

@bot.event
async def on_message(message):
    if message.author.bot or not message.guild:
        return

    guild_id = message.guild.id
    user_id = message.author.id

    if guild_id not in aktif_kanallar:
        aktif_kanallar[guild_id] = {ch.id for ch in message.guild.text_channels}
    if message.channel.id not in aktif_kanallar[guild_id]:
        return

    mesaj_kucuk = message.content.lower()
    if mesaj_kucuk == "!ip" or mesaj_kucuk == "ip ne":
        await message.channel.send(embed=discord.Embed(title="🌐 Sunucu Bilgisi", description="Sunucu IP adresimiz: **oyna.sunucuadi.com**", color=discord.Color.blue()))
        return

    if guild_id in engelliler and user_id in engelliler[guild_id]:
        try:
            await message.delete()
        except discord.Forbidden:
            pass
        return

    # Sunucu sahibi veya yöneticiler filtrelere takılmaz
    if message.author.id == message.guild.owner_id or message.author.guild_permissions.administrator:
        await bot.process_commands(message)
        return

    # Artırılmış Spam Koruması (4 saniyede 3 mesaj üst üste gelirse engellenir)
    simdi = time.time()
    anahtar_spam = (guild_id, user_id)
    spam_takip.setdefault(anahtar_spam, [])
    spam_takip[anahtar_spam] = [t for t in spam_takip[anahtar_spam] if simdi - t < 4]
    spam_takip[anahtar_spam].append(simdi)

    if len(spam_takip[anahtar_spam]) >= 3:
        try:
            await message.delete()
            await message.channel.send(f"⚠️ {message.author.mention}, spam yapmayı durdur! Çok hızlı mesaj atıyorsun.", delete_after=4)
        except discord.Forbidden:
            pass
        return

    # Geliştirilmiş Küfür Koruması
    kelimeler = mesaj_kucuk.split()
    if any(kufur in mesaj_kucuk or kufur in kelimeler for kufur in KUFURLER):
        try:
            await message.delete()
        except discord.Forbidden:
            pass

        bugun = datetime.now().strftime("%Y-%m-%d")
        anahtar_kufur = (guild_id, user_id, bugun)
        kufur_sayaci[anahtar_kufur] = kufur_sayaci.get(anahtar_kufur, 0) + 1
        sayi = kufur_sayaci[anahtar_kufur]

        # Küfür sınırı 3'e düşürüldü (Daha sıkı filtre)
        if sayi >= 3:
            try:
                await message.author.timeout(timedelta(hours=2), reason="3 kez küfür sınırı aşıldı.")
                await message.channel.send(f"🔇 {message.author.mention} 3 kez küfür ettiği için 2 saat susturuldu!")
                await log_gonder(message.guild, "🔇 Ototimeout", f"**Kullanıcı:** {message.author.mention} (Küfür sınırı)", discord.Color.orange())
                kufur_sayaci[anahtar_kufur] = 0
            except discord.Forbidden:
                pass
        else:
            await message.channel.send(f"🚫 {message.author.mention}, küfür yasak! (Uyarı: **{sayi}/3**)", delete_after=5)
        return

    await bot.process_commands(message)

# --- /a KOMUTLARI ---
class AtlasKomutlari(app_commands.Group):
    def __init__(self):
        super().__init__(name="a", description="AtlasBot gelişmiş yönetim ve eğlence komutları")

    @app_commands.command(name="help", description="AtlasBot komut listesini gösterir.")
    async def help_cmd(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🤖 AtlasBot Komut Listesi (Slash Komutları)",
            description="Tüm komutlar **`/a [komut]`** şeklinde çalışır:",
            color=discord.Color.blue()
        )
        embed.add_field(name="/a sunucu-kur", value="Sunucuyu şablona göre kurar 🛠️", inline=False)
        embed.add_field(name="/a kilit", value="Kanalı üyelerin yazmasına kapatır 🔒", inline=False)
        embed.add_field(name="/a ac", value="Kanalı tekrar yazmaya açar 🔓", inline=False)
        embed.add_field(name="/a bomb", value="Sunucudaki tüm kanal ve kategorileri siler 💣", inline=False)
        embed.add_field(name="/a ping", value="Bot gecikmesini ölçer 🏓", inline=False)
        embed.add_field(name="/a ship", value="Aşk / uyum ölçer ❤️", inline=False)
        embed.add_field(name="/a 8ball [soru]", value="Sihirli 8 küre 🔮", inline=False)
        embed.add_field(name="/a coinflip", value="Yazı tura atar 🪙", inline=False)
        embed.add_field(name="/a temizle", value="Mesaj siler 🧹", inline=False)
        embed.add_field(name="/a mute / kick / ban", value="Yönetim komutları 🔨", inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="kilit", description="Bulunduğunuz kanalı sadece sunucu sahibine/yöneticilere açacak şekilde kilitler.")
    async def kilit(self, interaction: discord.Interaction):
        # Sadece sunucu sahibi veya yöneticiler kullanabilir
        if interaction.user.id != interaction.guild.owner_id and not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Bu komutu sadece sunucu sahibi veya yöneticiler kullanabilir!", ephemeral=True)
            return

        await interaction.response.defer(thinking=True)
        try:
            overwrite = interaction.channel.overwrites_for(interaction.guild.default_role)
            overwrite.send_messages = False
            await interaction.channel.set_permissions(interaction.guild.default_role, overwrite=overwrite)
            await interaction.followup.send("🔒 **Kanal kilitlendi!** Artık sadece yetkililer mesaj yazabilir.")
            await log_gonder(interaction.guild, "🔒 Kanal Kilitlendi", f"**Kanal:** {interaction.channel.mention}\n**Yetkili:** {interaction.user.mention}", discord.Color.red())
        except Exception as e:
            await interaction.followup.send(f"❌ Kanal kilitlenirken hata oluştu: {e}", ephemeral=True)

    @app_commands.command(name="ac", description="Kilitlenmiş kanalı tekrar üyelerin yazmasına açar.")
    async def ac(self, interaction: discord.Interaction):
        if interaction.user.id != interaction.guild.owner_id and not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Bu komutu sadece sunucu sahibi veya yöneticiler kullanabilir!", ephemeral=True)
            return

        await interaction.response.defer(thinking=True)
        try:
            overwrite = interaction.channel.overwrites_for(interaction.guild.default_role)
            overwrite.send_messages = True
            await interaction.channel.set_permissions(interaction.guild.default_role, overwrite=overwrite)
            await interaction.followup.send("🔓 **Kanal kilidi açıldı!** Artık herkes mesaj yazabilir.")
            await log_gonder(interaction.guild, "🔓 Kanal Açıldı", f"**Kanal:** {interaction.channel.mention}\n**Yetkili:** {interaction.user.mention}", discord.Color.green())
        except Exception as e:
            await interaction.followup.send(f"❌ Kanal açılırken hata oluştu: {e}", ephemeral=True)

    @app_commands.command(name="ping", description="Botun anlık gecikme süresini (ms) gösterir.")
    async def ping(self, interaction: discord.Interaction):
        gecikme = round(bot.latency * 1000)
        embed = discord.Embed(title="🏓 Pong!", description=f"Botun gecikme süresi: **{gecikme}ms**", color=discord.Color.green())
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="sunucu-kur", description="Sunucuyu roller, kategoriler ve kanallarla donatır.")
    @app_commands.checks.has_permissions(administrator=True)
    async def sunucu_kur(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True)
        guild = interaction.guild

        for rol_adi, renk in SUNUCU_ROLLERI:
            if not discord.utils.get(guild.roles, name=rol_adi):
                try:
                    await guild.create_role(name=rol_adi, color=renk)
                except Exception as e:
                    print(f"Rol hatası: {e}")

        for kategori_adi, kanallar in SUNUCU_SABLONU:
            try:
                kategori = await guild.create_category(kategori_adi)
                for tur, kanal_adi in kanallar:
                    if tur == "text":
                        yeni_kanal = await guild.create_text_channel(kanal_adi, category=kategori)
                        aktif_kanallar.setdefault(guild.id, set()).add(yeni_kanal.id)
                    elif tur == "voice":
                        await guild.create_voice_channel(kanal_adi, category=kategori)
            except Exception as e:
                print(f"Kategori hatası: {e}")

        aktif_kanallar[guild.id] = {ch.id for ch in guild.text_channels}

        await log_gonder(guild, "🛠️ Sunucu Kuruldu", f"Şablon {interaction.user.mention} tarafından kuruldu.", discord.Color.green())
        await interaction.followup.send("✅ **Kurulum tamamlandı!** Roller ve zengin kanal şablonu yerini aldı.")

    @app_commands.command(name="bomb", description="Sunucudaki tüm kanal ve kategorileri kökten siler!")
    @app_commands.checks.has_permissions(administrator=True)
    async def bomb(self, interaction: discord.Interaction):
        await interaction.response.defer(thinking=True, ephemeral=True)
        guild = interaction.guild
        
        silinen_kanal_sayisi = len(guild.channels)
        
        for kanal in guild.channels:
            try:
                await kanal.delete()
            except Exception:
                pass
                
        aktif_kanallar[guild.id] = set()
        await interaction.followup.send(f"💣 **BOMB PATLATILDI!** Toplam {silinen_kanal_sayisi} kanal ve kategori silindi.", ephemeral=True)

    @app_commands.command(name="ship", description="İki kişiyi ship'ler ve uyum yüzdesi hesaplar.")
    async def ship(self, interaction: discord.Interaction, kisi1: discord.Member, kisi2: discord.Member = None):
        if kisi2 is None:
            kisi2 = interaction.user
        
        yuzde = random.randint(0, 100)
        embed = discord.Embed(
            title="❤️ Aşk / Ship Ölçer ❤️",
            description=f"**{kisi1.mention}** 💘 **{kisi2.mention}**\n\n**Uyum Yüzdesi:** %{yuzde}",
            color=discord.Color.magenta()
        )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="8ball", description="Sihirli 8 küre sorduğun soruya cevap verir.")
    async def eight_ball(self, interaction: discord.Interaction, soru: str):
        cevaplar = ["Kesinlikle öyle.", "Buna kesinlikle güvenebilirsin.", "Kesinlikle hayır.", "İçimden bir ses asla diyor."]
        secim = random.choice(cevaplar)
        embed = discord.Embed(title="🔮 Sihirli 8 Küre", color=discord.Color.purple())
        embed.add_field(name="Soru:", value=soru, inline=False)
        embed.add_field(name="Cevap:", value=secim, inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="coinflip", description="Yazı mı Tura mı atar.")
    async def coinflip(self, interaction: discord.Interaction):
        sonuc = random.choice(["Yazı 🪙", "Tura 🪙"])
        embed = discord.Embed(title="🪙 Para Atışı", description=f"Sonuç: **{sonuc}**", color=discord.Color.gold())
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="temizle", description="Belirtilen sayıda mesajı siler.")
    @yonetici_veya_yetkili()
    async def temizle(self, interaction: discord.Interaction, miktar: int):
        await interaction.response.defer(ephemeral=True)
        silinen = await interaction.channel.purge(limit=miktar)
        await log_gonder(interaction.guild, "🧹 Mesajlar Temizlendi", f"**Kanal:** {interaction.channel.mention}\n**Miktar:** {len(silinen)}\n**Yetkili:** {interaction.user.mention}", discord.Color.orange())
        await interaction.followup.send(f"🧹 **{len(silinen)}** mesaj temizlendi.", ephemeral=True)

    @app_commands.command(name="mute", description="Kullanıcıyı belirtilen dakika kadar susturur.")
    @yonetici_veya_yetkili()
    async def mute(self, interaction: discord.Interaction, kullanici: discord.Member, dakika: int, sebep: str = "Belirtilmedi"):
        try:
            await kullanici.timeout(timedelta(minutes=dakika), reason=sebep)
            await log_gonder(interaction.guild, "🔇 Süreli Mute", f"**Hedef:** {kullanici.mention}\n**Süre:** {dakika} dk\n**Sebep:** {sebep}", discord.Color.orange())
            await interaction.response.send_message(f"🔇 {kullanici.mention} **{dakika} dakika** süreyle susturuldu.")
        except Exception as e:
            await interaction.response.send_message(f"❌ Susturulamadı: {e}", ephemeral=True)

    @app_commands.command(name="kick", description="Kullanıcıyı sunucudan atar.")
    @yonetici_veya_yetkili()
    async def kick(self, interaction: discord.Interaction, kullanici: discord.Member, sebep: str = "Belirtilmedi"):
        await kullanici.kick(reason=sebep)
        await log_gonder(interaction.guild, "👢 Kick", f"**Hedef:** {kullanici.mention}\n**Sebep:** {sebep}", discord.Color.red())
        await interaction.response.send_message(f"👢 {kullanici.mention} atıldı.")

    @app_commands.command(name="ban", description="Kullanıcıyı yasaklar.")
    @yonetici_veya_yetkili()
    async def ban(self, interaction: discord.Interaction, kullanici: discord.Member, sebep: str = "Belirtilmedi"):
        await kullanici.ban(reason=sebep)
        await log_gonder(interaction.guild, "🔨 Ban", f"**Hedef:** {kullanici.mention}\n**Sebep:** {sebep}", discord.Color.dark_red())
        await interaction.response.send_message(f"🔨 {kullanici.mention} yasaklandı.")

bot.tree.add_command(AtlasKomutlari())

keep_alive()
TOKEN = os.environ.get("DISCORD_TOKEN")
if TOKEN:
    bot.run(TOKEN)
else:
    print("HATA: Token bulunamadı!")
