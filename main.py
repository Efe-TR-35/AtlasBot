import os
import time
import random
from datetime import datetime, timedelta
import discord
from discord import app_commands
from discord.ext import commands
from flask import Flask
from threading import Thread

# 1. Flask Web Sunucusu (Render için keep-alive)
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

# Yasaklı Kelimeler Listesi
KUFURLER = ["küfür1", "küfür2", "aq", "amk", "sg", "oç", "piç", "yavşak", "mal", "salak", "gerizekalı"]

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

# Detaylı ve Düzenli Sunucu Şablonu
SUNUCU_SABLONU = [
    ("📌 BİLGİLENDİRME", [
        ("text", "📌-kurallar"),
        ("text", "📣-duyurular"),
        ("text", "📥-gelen-giden")
    ]),
    ("🎬 İÇERİK & YAYIN", [
        ("text", "📢-video-duyuru"),
        ("text", "📺-canli-yayin"),
        ("text", "💡-video-fikirleri"),
        ("text", "💬-chat-ve-fan")
    ]),
    ("💬 GENEL TOPLULUK", [
        ("text", "💬-sohbet"),
        ("text", "🤖-bot-komut"),
        ("text", "🖼️-gorsel-paylasim"),
        ("text", "❤️-ship-odasi")
    ]),
    ("🛡️ YÖNETİM", [
        ("text", "🗣️-yetkili-chat"),
        ("text", "📜-mod-log"),
        ("text", "🤖-albe-bot-log")
    ]),
    ("🔊 SES KANALLARI", [
        ("voice", "🎬 Yayın Ekibi"),
        ("voice", "🔊 Sohbet 1"),
        ("voice", "🔊 Sohbet 2"),
        ("voice", "🔒 Yetkili Odası"),
        ("voice", "💤 AFK")
    ]),
    ("🎟️ DESTEK", [
        ("text", "📜-destek-kurallari"),
        ("text", "🎟️-destek-talebi")
    ]),
    ("🎭 ROL SEÇİMİ", [
        ("text", "📋-rol-bilgi")
    ])
]

# Log Gönderme Fonksiyonu
async def log_gonder(guild: discord.Guild, baslik: str, aciklama: str, renk: discord.Color = discord.Color.blue()):
    log_kanali = discord.utils.get(guild.text_channels, name="📜-mod-log")
    if not log_kanali:
        log_kanali = discord.utils.get(guild.text_channels, name="mod-log")
    if not log_kanali:
        log_kanali = discord.utils.get(guild.text_channels, name="log")
    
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
    print(f"{bot.user} aktif ve komutlar devrede!")
    await bot.change_presence(activity=discord.Activity(type=discord.ActivityType.playing, name="/a help | AtlasBot v2.2"))
    
    for guild in bot.guilds:
        aktif_kanallar[guild.id] = {ch.id for ch in guild.text_channels}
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

    if message.author.guild_permissions.administrator:
        await bot.process_commands(message)
        return

    # Spam Koruması
    simdi = time.time()
    anahtar_spam = (guild_id, user_id)
    spam_takip.setdefault(anahtar_spam, [])
    spam_takip[anahtar_spam] = [t for t in spam_takip[anahtar_spam] if simdi - t < 5]
    spam_takip[anahtar_spam].append(simdi)

    if len(spam_takip[anahtar_spam]) >= 5:
        try:
            await message.delete()
            await message.channel.send(f"⚠️ {message.author.mention}, spam yapmayı durdur!", delete_after=4)
        except discord.Forbidden:
            pass
        return

    # Küfür Koruması
    if any(kelime in mesaj_kucuk.split() or kelime in mesaj_kucuk for kelime in KUFURLER):
        try:
            await message.delete()
        except discord.Forbidden:
            pass

        bugun = datetime.now().strftime("%Y-%m-%d")
        anahtar_kufur = (guild_id, user_id, bugun)
        kufur_sayaci[anahtar_kufur] = kufur_sayaci.get(anahtar_kufur, 0) + 1
        sayi = kufur_sayaci[anahtar_kufur]

        if sayi >= 5:
            try:
                await message.author.timeout(timedelta(hours=1), reason="5 kez küfür sınırı aşıldı.")
                await message.channel.send(f"🔇 {message.author.mention} 5 kez küfür ettiği için 1 saat susturuldu!")
                await log_gonder(message.guild, "🔇 Otomatik Timeout", f"**Kullanıcı:** {message.author.mention}", discord.Color.orange())
                kufur_sayaci[anahtar_kufur] = 0
            except discord.Forbidden:
                pass
        else:
            await message.channel.send(f"🚫 {message.author.mention}, küfür yasak! (Uyarı: **{sayi}/5**)", delete_after=5)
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
        embed.add_field(name="/a bomb", value="Sunucudaki tüm kanal ve kategorileri siler 💣", inline=False)
        embed.add_field(name="/a ping", value="Bot gecikmesini ölçer 🏓", inline=False)
        embed.add_field(name="/a ship", value="Aşk / uyum ölçer ❤️", inline=False)
        embed.add_field(name="/a 8ball", value="Sihirli 8 küre 🔮", inline=False)
        embed.add_field(name="/a coinflip", value="Yazı tura atar 🪙", inline=False)
        embed.add_field(name="/a userinfo", value="Kullanıcı bilgisi 👤", inline=False)
        embed.add_field(name="/a serverinfo", value="Sunucu istatistikleri 📊", inline=False)
        embed.add_field(name="/a temizle", value="Mesaj siler 🧹", inline=False)
        embed.add_field(name="/a mute", value="Süreli susturur 🔇", inline=False)
        embed.add_field(name="/a kick / ban", value="Atar / yasaklar 🔨", inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="ping", description="Botun anlık gecikme süresini (ms) gösterir.")
    async def ping(self, interaction: discord.Interaction):
        gecikme = round(bot.latency * 1000)
        embed = discord.Embed(title="🏓 Pong!", description=f"Botun gecikme süresi: **{gecikme}ms**", color=discord.Color.green())
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="sunucu-kur", description="Sunucuyu roller, kategoriler ve kanallarla donatır.")
    @app_commands.checks.has_permissions(administrator=True)
    async def sunucu_kur(self, interaction: discord.Interaction):
        # Zaman aşımını önlemek için botun "düşündüğünü" belirtiyoruz
        await interaction.response.defer(thinking=True)
        guild = interaction.guild

        for rol_adi, renk in SUNUCU_ROLLERI:
            if not discord.utils.get(guild.roles, name=rol_adi):
                try:
                    await guild.create_role(name=rol_adi, color=renk)
                except Exception:
                    pass

        try:
            await guild.create_voice_channel(f"👥 Toplam Üye: {guild.member_count}")
            bot_sayisi = sum(1 for m in guild.members if m.bot)
            await guild.create_voice_channel(f"🤖 Botlar: {bot_sayisi}")
        except Exception:
            pass

        for kategori_adi, kanallar in SUNUCU_SABLONU:
            kategori = await guild.create_category(kategori_adi)
            for tur, kanal_adi in kanallar:
                if tur == "text":
                    yeni_kanal = await guild.create_text_channel(kanal_adi, category=kategori)
                    aktif_kanallar.setdefault(guild.id, set()).add(yeni_kanal.id)
                elif tur == "voice":
                    await guild.create_voice_channel(kanal_adi, category=kategori)

        await log_gonder(guild, "🛠️ Sunucu Kuruldu", f"Şablon {interaction.user.mention} tarafından kuruldu.", discord.Color.green())
        await interaction.followup.send("✅ **Kurulum tamamlandı!** Her şey tertemiz ve yerli yerinde.")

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
                
        await interaction.followup.send(f"💣 **BOMB PATLATILDI!** Toplam {silinen_kanal_sayisi} kanal ve kategori silindi.", ephemeral=True)

    @app_commands.command(name="ship", description="İki kişiyi ship'ler ve uyum yüzdesi hesaplar.")
    async def ship(self, interaction: discord.Interaction, kisi1: discord.Member, kisi2: discord.Member = None):
        if kisi2 is None:
            kisi2 = interaction.user
        
        yuzde = random.randint(0, 100)
        if yuzde > 85:
            yorum = "💞 Ruh eşisiniz! Düğün ne zaman?"
        elif yuzde > 50:
            yorum = "💖 Fena değil, aranızda bi elektrik var!"
        else:
            yorum = "💀 Bunlardan ancak acımasız kanka olur."

        embed = discord.Embed(
            title="❤️ Aşk / Ship Ölçer ❤️",
            description=f"**{kisi1.mention}** 💘 **{kisi2.mention}**\n\n**Uyum Yüzdesi:** %{yuzde}\n*{yorum}*",
            color=discord.Color.magenta()
        )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="8ball", description="Sihirli 8 küre sorduğun soruya cevap verir.")
    async def eight_ball(self, interaction: discord.Interaction, soru: str):
        cevaplar = [
            "Kesinlikle öyle.", "Buna kesinlikle güvenebilirsin.", "Büyük bir olasılıkla.", 
            "Görünüşe göre iyi.", "Şu an tam söyleyemem, sonra tekrar sor.", "Tekrar sorsan iyi olur.", 
            "Bunu hiç sormamış ol.", "Kesinlikle hayır.", "Pek güven vermiyor.", "İçimden bir ses asla diyor."
        ]
        secim = random.choice(cevaplar)
        embed = discord.Embed(title="🔮 Sihirli 8 Küre", color=discord.Color.purple())
        embed.add_field(name="Soru:", value=soru, inline=False)
        embed.add_field(name="Cevap:", value=secim, inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="coinflip", description="Yazı mı Tura mı atar.")
    async def coinflip(self, interaction: discord.Interaction):
        sonuc = random.choice(["Yazı 🪙", "Tura 🪙"])
        embed = discord.Embed(title="🪙 Para Atışı", description=f"Para havaya döndü ve gelen sonuç: **{sonuc}**", color=discord.Color.gold())
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="userinfo", description="Kullanıcı hakkında detaylı bilgi gösterir.")
    async def userinfo(self, interaction: discord.Interaction, kullanici: discord.Member = None):
        kullanici = kullanici or interaction.user
        roller = [rol.mention for rol in kullanici.roles if rol != interaction.guild.default_role]
        roller_str = ", ".join(roller) if roller else "Rolü yok"

        embed = discord.Embed(title=f"👤 Kullanıcı Bilgisi: {kullanici.name}", color=kullanici.color)
        embed.set_thumbnail(url=kullanici.display_avatar.url)
        embed.add_field(name="Kullanıcı ID", value=kullanici.id, inline=True)
        embed.add_field(name="Sunucuya Katılım", value=kullanici.joined_at.strftime("%d/%m/%Y"), inline=True)
        embed.add_field(name="Hesap Oluşturma", value=kullanici.created_at.strftime("%d/%m/%Y"), inline=True)
        embed.add_field(name=f"Roller ({len(roller)})", value=roller_str, inline=False)
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="serverinfo", description="Sunucu hakkında detaylı bilgi gösterir.")
    async def serverinfo(self, interaction: discord.Interaction):
        guild = interaction.guild
        toplam_uye = guild.member_count
        bot_sayisi = sum(1 for m in guild.members if m.bot)
        insan_sayisi = toplam_uye - bot_sayisi

        embed = discord.Embed(title=f"📊 {guild.name} Sunucu Bilgileri", color=discord.Color.blue())
        if guild.icon:
            embed.set_thumbnail(url=guild.icon.url)
        embed.add_field(name="Kuruluş Tarihi", value=guild.created_at.strftime("%d/%m/%Y"), inline=True)
        embed.add_field(name="Sunucu Sahibi", value=f"<@{guild.owner_id}>" if guild.owner_id else "Bilinmiyor", inline=True)
        embed.add_field(name="Toplam Üye", value=f"👥 {toplam_uye} (İnsan: {insan_sayisi}, Bot: {bot_sayisi})", inline=False)
        embed.add_field(name="Kanal Sayısı", value=f"💬 {len(guild.text_channels)} Metin | 🔊 {len(guild.voice_channels)} Ses", inline=False)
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
            await log_gonder(interaction.guild, "🔇 Süreli Mute (Timeout)", f"**Hedef:** {kullanici.mention}\n**Süre:** {dakika} dakika\n**Sebep:** {sebep}\n**Yetkili:** {interaction.user.mention}", discord.Color.orange())
            await interaction.response.send_message(f"🔇 {kullanici.mention} **{dakika} dakika** süreyle susturuldu. Sebep: {sebep}")
        except Exception as e:
            await interaction.response.send_message(f"❌ Susturulamadı: {e}", ephemeral=True)

    @app_commands.command(name="kick", description="Kullanıcıyı sunucudan atar.")
    @yonetici_veya_yetkili()
    async def kick(self, interaction: discord.Interaction, kullanici: discord.Member, sebep: str = "Belirtilmedi"):
        await kullanici.kick(reason=sebep)
        await log_gonder(interaction.guild, "👢 Kick", f"**Hedef:** {kullanici.mention}\n**Sebep:** {sebep}\n**Yetkili:** {interaction.user.mention}", discord.Color.red())
        await interaction.response.send_message(f"👢 {kullanici.mention} atıldı. Sebep: {sebep}")

    @app_commands.command(name="ban", description="Kullanıcıyı yasaklar.")
    @yonetici_veya_yetkili()
    async def ban(self, interaction: discord.Interaction, kullanici: discord.Member, sebep: str = "Belirtilmedi"):
        await kullanici.ban(reason=sebep)
        await log_gonder(interaction.guild, "🔨 Ban", f"**Hedef:** {kullanici.mention}\n**Sebep:** {sebep}\n**Yetkili:** {interaction.user.mention}", discord.Color.dark_red())
        await interaction.response.send_message(f"🔨 {kullanici.mention} yasaklandı. Sebep: {sebep}")

bot.tree.add_command(AtlasKomutlari())

keep_alive()
TOKEN = os.environ.get("DISCORD_TOKEN")
if TOKEN:
    bot.run(TOKEN)
else:
    print("HATA: Token bulunamadı!")
          
