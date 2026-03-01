# app.py
"""
ফ্লাস্ক অ্যাপ - রেন্ডারে হোস্টিং এর জন্য
"""
import os
import threading
import logging
from flask import Flask, jsonify, request
from dotenv import load_dotenv

from src.bot import FacebookPersonalBot
from src.cookie_manager import CookieManager
from src.utils import setup_logger, clean_old_logs

# লোড এনভায়রনমেন্ট
load_dotenv()

# লগিং সেটআপ
logger = setup_logger()

# ফ্লাস্ক অ্যাপ
app = Flask(__name__)

# গ্লোবাল বট অবজেক্ট
bot = None
bot_thread = None

def start_bot():
    """
    বট স্টার্ট করার ফাংশন
    """
    global bot
    
    logger.info("🚀 বট স্টার্ট হচ্ছে...")
    
    # কুকি ফাইল চেক
    cookie_file = os.getenv('COOKIE_FILE', 'cookies/cookies.txt')
    
    if not os.path.exists(cookie_file):
        logger.error(f"❌ কুকি ফাইল পাওয়া যায়নি: {cookie_file}")
        logger.error("দয়া করে cookies.txt ফাইলটি cookies/ ফোল্ডারে রাখুন")
        return
    
    # কুকি লোড
    cookies = CookieManager.load_from_txt(cookie_file)
    
    if not cookies:
        logger.error("❌ কুকি লোড করা যায়নি")
        return
    
    try:
        # বট ইনিশিয়ালাইজ
        bot = FacebookPersonalBot(cookies)
        
        if bot.isLoggedIn():
            # ব্যাকগ্রাউন্ড টাস্ক শুরু
            bot.start_background_tasks()
            
            # পুরনো লগ ক্লিন
            clean_old_logs()
            
            logger.info("✅ বট সফলভাবে চালু হয়েছে!")
            
            # বট চালু রাখো
            bot.listen()
        else:
            logger.error("❌ বট লগিন করতে পারেনি")
            
    except Exception as e:
        logger.error(f"❌ বট চালু করতে সমস্যা: {e}")
        import traceback
        traceback.print_exc()

@app.route('/')
def home():
    """হোম পেজ"""
    return """
    <html>
        <head>
            <title>ফেসবুক পার্সোনাল বট</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 40px; background: #f0f2f5; }
                .container { max-width: 600px; margin: auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
                h1 { color: #1877f2; }
                .status { padding: 20px; background: #e8f5e9; border-radius: 5px; margin: 20px 0; }
                .success { color: #2e7d32; }
            </style>
        </head>
        <body>
            <div class="container">
                <h1>🤖 ফেসবুক পার্সোনাল বট</h1>
                <div class="status">
                    <h2 class="success">✅ বট চলছে!</h2>
                    <p>তোমার ফেসবুক বট সফলভাবে রেন্ডারে চলছে।</p>
                </div>
                <p>স্ট্যাটাস দেখতে: <a href="/status">/status</a></p>
            </div>
        </body>
    </html>
    """

@app.route('/status')
def status():
    """বটের স্ট্যাটাস দেখায়"""
    if bot and bot.isLoggedIn():
        stats = bot.get_stats()
        return jsonify({
            "status": "running",
            "bot": {
                "user_id": stats['user_id'],
                "friends_count": stats['friends_count'],
                "messages_processed": stats['messages_processed'],
                "uptime_hours": stats['uptime_hours']
            }
        })
    else:
        return jsonify({
            "status": "offline",
            "message": "বট চলছে না বা লগিন নেই"
        }), 503

@app.route('/health')
def health():
    """হেলথ চেক"""
    return jsonify({
        "status": "alive",
        "time": str(datetime.now())
    })

@app.route('/stats')
def stats():
    """ডিটেইল স্ট্যাটস"""
    if not bot:
        return jsonify({"error": "বট চালু নেই"}), 404
    
    return jsonify({
        "bot_stats": bot.get_stats(),
        "system": {
            "python_version": os.sys.version,
            "cwd": os.getcwd()
        }
    })

# ডেটা ফোল্ডার তৈরি
if not os.path.exists('data'):
    os.makedirs('data')

if not os.path.exists('cookies'):
    os.makedirs('cookies')

if not os.path.exists('logs'):
    os.makedirs('logs')

# আলাদা থ্রেডে বট চালু করো
if __name__ != '__main__' or os.getenv('RENDER'):
    # রেন্ডারে বা ইম্পোর্ট করার সময় বট চালু করো
    bot_thread = threading.Thread(target=start_bot, daemon=True)
    bot_thread.start()

if __name__ == '__main__':
    # লোকালি চালানোর সময়
    bot_thread = threading.Thread(target=start_bot, daemon=True)
    bot_thread.start()
    
    port = int(os.getenv('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)