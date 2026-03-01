# src/cookie_manager.py
"""
কুকি ম্যানেজমেন্টের জন্য হেল্পার ফাংশন
"""
import os
import pickle
import logging

logger = logging.getLogger(__name__)

class CookieManager:
    @staticmethod
    def load_from_txt(filename):
        """
        cookies.txt ফাইল থেকে কুকি লোড করে
        """
        cookies = {}
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                for line in f:
                    # নেটস্কেপ ফরম্যাটের কুকি পার্স
                    if not line.startswith('#') and line.strip():
                        parts = line.strip().split('\t')
                        if len(parts) >= 7:
                            # ডোমেইন, ফ্ল্যাগ, পাথ, সিকিউর, এক্সপায়ারি, নাম, ভ্যালু
                            name = parts[5]
                            value = parts[6]
                            cookies[name] = value
            
            logger.info(f"✅ {len(cookies)} টি কুকি লোড হয়েছে {filename} থেকে")
            return cookies
        except Exception as e:
            logger.error(f"❌ কুকি লোড করতে সমস্যা: {e}")
            return {}
    
    @staticmethod
    def load_from_pickle(filename):
        """
        পিকল ফাইল থেকে কুকি লোড করে
        """
        try:
            with open(filename, 'rb') as f:
                cookies = pickle.load(f)
                logger.info(f"✅ পিকল ফাইল থেকে {len(cookies)} টি কুকি লোড হয়েছে")
                return cookies
        except:
            return {}
    
    @staticmethod
    def save_to_pickle(cookies, filename):
        """
        কুকি পিকল ফাইলে সেভ করে
        """
        with open(filename, 'wb') as f:
            pickle.dump(cookies, f)
            logger.info(f"✅ কুকি সেভ করা হয়েছে {filename}-এ")