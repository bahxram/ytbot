import os
import asyncio
import tempfile
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
import yt_dlp

BOT_TOKEN = os.environ.get("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Salam! 🎬\n\nYouTube video linkini göndər, mən yükləyib sənə göndərim.\n\n"
        "⚠️ 50MB-dan böyük videolar üçün yükləmə linki veriləcək."
    )

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    
    if "youtube.com" not in text and "youtu.be" not in text:
        await update.message.reply_text("❌ Zəhmət olmasa YouTube linki göndər.")
        return
    
    msg = await update.message.reply_text("⏳ Video yüklənir, bir az gözlə...")
    
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, "%(title)s.%(ext)s")
            
            ydl_opts = {
                "format": "best[filesize<50M]/best[height<=720]/best",
                "outtmpl": output_path,
                "quiet": True,
                "no_warnings": True,
            }
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(text, download=False)
                title = info.get("title", "Video")
                duration = info.get("duration", 0)
                filesize = info.get("filesize") or info.get("filesize_approx") or 0
                
                await msg.edit_text(f"📹 *{title}*\n⏱ {duration//60}:{duration%60:02d}\n\n⬇️ Yüklənir...", parse_mode="Markdown")
                
                if filesize and filesize > 50 * 1024 * 1024:
                    await msg.edit_text(
                        f"⚠️ Bu video çox böyükdür ({filesize//1024//1024}MB).\n\n"
                        f"📹 *{title}*\n"
                        f"🔗 Birbaşa link: {text}",
                        parse_mode="Markdown"
                    )
                    return
                
                ydl.download([text])
                
                files = os.listdir(tmpdir)
                if not files:
                    await msg.edit_text("❌ Video yüklənə bilmədi.")
                    return
                
                video_file = os.path.join(tmpdir, files[0])
                file_size_mb = os.path.getsize(video_file) / 1024 / 1024
                
                if file_size_mb > 50:
                    await msg.edit_text(
                        f"⚠️ Video {file_size_mb:.1f}MB-dır, Telegram limiti aşır.\n\n"
                        f"📹 *{title}*\n🔗 {text}",
                        parse_mode="Markdown"
                    )
                    return
                
                await msg.edit_text(f"📤 Göndərilir... ({file_size_mb:.1f}MB)")
                
                with open(video_file, "rb") as f:
                    await update.message.reply_video(
                        video=f,
                        caption=f"🎬 {title}",
                        supports_streaming=True,
                        read_timeout=120,
                        write_timeout=120,
                    )
                
                await msg.delete()
    
    except yt_dlp.utils.DownloadError as e:
        await msg.edit_text(f"❌ Xəta: Video tapılmadı və ya yüklənə bilmədi.\n\n{str(e)[:200]}")
    except Exception as e:
        await msg.edit_text(f"❌ Gözlənilməz xəta: {str(e)[:200]}")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(MessageHandler(filters.COMMAND & filters.Regex("^/start"), start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Bot işləyir...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
