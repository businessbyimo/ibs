# src/utils.py
"""
ইউটিলিটি ফাংশন
"""
import logging
import os
from datetime import datetime

def setup_logger():
    """
    লগিং সেটআপ করে
    """
    # logs ফোল্ডার তৈরি
    if not os.path.exists('logs'):
        os.makedirs('logs')
    
    # লগ ফাইলের নাম টাইমস্ট্যাম্প সহ
    log_filename = f"logs/bot_{datetime.now().strftime('%Y%m%d')}.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_filename, encoding='utf-8'),
            logging.StreamHandler()  # কনসোলেও দেখাবে
        ]
    )
    
    return logging.getLogger(__name__)

def clean_old_logs(days=7):
    """
    ৭ দিনের পুরনো লগ ফাইল ডিলিট করে
    """
    import time
    now = time.time()
    
    if not os.path.exists('logs'):
        return
    
    for f in os.listdir('logs'):
        f_path = os.path.join('logs', f)
        if os.stat(f_path).st_mtime < now - days * 86400:
            os.remove(f_path)
            print(f"🗑️ পুরনো লগ ডিলিট: {f}")