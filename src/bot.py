# src/bot.py
"""
মেইন ফেসবুক বট ক্লাস
"""
import time
import threading
import logging
import pickle
import re
from datetime import datetime
from fbchat import Client
from fbchat.models import *

from src.qna_database import QnADatabase
from src.cookie_manager import CookieManager

logger = logging.getLogger(__name__)

class FacebookPersonalBot(Client):
    def __init__(self, cookies, **kwargs):
        """
        বট ইনিশিয়ালাইজেশন
        cookies: ডিকশনারি আকারে কুকি
        """
        # সুপার ক্লাসে কুকি পাঠাও
        super().__init__("", "", session_cookies=cookies, **kwargs)
        
        # ডাটাবেস লোড
        self.qna = QnADatabase()
        
        # প্রসেস করা মেসেজ ট্র্যাক রাখতে
        self.processed_messages = set()
        self.processed_messages_file = "data/processed_messages.pkl"
        
        # ফ্রেন্ড লিস্ট
        self.friends_list = []
        self.friends_list_file = "data/friends_list.pkl"
        
        # স্ট্যাটাস
        self.start_time = datetime.now()
        self.message_count = 0
        
        # আগের ডাটা লোড করার চেষ্টা
        self.load_processed_messages()
        self.load_friends_list()
        
        # লগিন চেক
        if self.isLoggedIn():
            logger.info(f"✅ বট সফলভাবে লগিন হয়েছে!")
            logger.info(f"👤 ইউজার আইডি: {self.uid}")
            logger.info(f"👥 মোট ফ্রেন্ড: {len(self.friends_list)}")
            
            # কারেন্ট ফ্রেন্ড লিস্ট আপডেট
            self.update_friends_list()
        else:
            logger.error("❌ লগিন ব্যর্থ! কুকি এক্সপায়ার হয়ে থাকতে পারে।")
    
    def load_processed_messages(self):
        """আগের প্রসেস করা মেসেজ লোড করে"""
        try:
            with open(self.processed_messages_file, 'rb') as f:
                self.processed_messages = pickle.load(f)
            logger.info(f"📝 {len(self.processed_messages)} টি প্রসেস করা মেসেজ লোড হয়েছে")
        except:
            self.processed_messages = set()
    
    def save_processed_messages(self):
        """প্রসেস করা মেসেজ সেভ করে"""
        try:
            with open(self.processed_messages_file, 'wb') as f:
                pickle.dump(self.processed_messages, f)
        except:
            pass
    
    def load_friends_list(self):
        """আগের ফ্রেন্ড লিস্ট লোড করে"""
        try:
            with open(self.friends_list_file, 'rb') as f:
                self.friends_list = pickle.load(f)
        except:
            self.friends_list = []
    
    def save_friends_list(self):
        """ফ্রেন্ড লিস্ট সেভ করে"""
        try:
            with open(self.friends_list_file, 'wb') as f:
                pickle.dump(self.friends_list, f)
        except:
            pass
    
    def update_friends_list(self):
        """কারেন্ট ফ্রেন্ড লিস্ট আপডেট করে"""
        try:
            current = self.fetch_all_friends()
            self.friends_list = [f.uid for f in current]
            self.save_friends_list()
            logger.info(f"👥 ফ্রেন্ড লিস্ট আপডেট: {len(self.friends_list)} জন")
        except Exception as e:
            logger.error(f"ফ্রেন্ড লিস্ট আপডেট করতে সমস্যা: {e}")
    
    def onMessage(self, author_id, message_object, thread_id, thread_type, **kwargs):
        """
        নতুন মেসেজ পেলে এই মেথড কল হয়
        """
        # নিজের মেসেজ ইগনোর করো
        if author_id == self.uid:
            return
        
        # ডুপ্লিকেট মেসেজ ইগনোর করো
        msg_id = message_object.uid
        if msg_id in self.processed_messages:
            return
        
        # মেসেজ আইডি সেভ করো
        self.processed_messages.add(msg_id)
        if len(self.processed_messages) > 10000:  # ১০০০০ এর বেশি রাখার দরকার নেই
            self.processed_messages = set(list(self.processed_messages)[-5000:])
        
        self.message_count += 1
        
        # মেসেজ টেক্সট নাও
        message_text = message_object.text or ""
        
        # স্ট্যাটাস লগ
        logger.info(f"📨 [{self.message_count}] মেসেজ from {author_id}: {message_text[:50]}...")
        
        # রিপ্লাই জেনারেট করো
        reply, category = self.qna.get_reply(message_text)
        
        logger.info(f"🎯 ক্যাটাগরি: {category}")
        
        # রিপ্লাই পাঠাও
        try:
            self.send(
                Message(text=reply),
                thread_id=thread_id,
                thread_type=thread_type
            )
            logger.info(f"✅ রিপ্লাই পাঠানো হয়েছে: {reply[:50]}...")
        except Exception as e:
            logger.error(f"❌ রিপ্লাই পাঠাতে সমস্যা: {e}")
        
        # মাঝে মাঝে সেভ করো
        if self.message_count % 50 == 0:
            self.save_processed_messages()
    
    def onFriendRequest(self, from_user_id, **kwargs):
        """
        ফ্রেন্ড রিকোয়েস্ট পেলে
        """
        try:
            # অটো অ্যাক্সেপ্ট
            self.accept_friend_request(from_user_id)
            logger.info(f"✅ ফ্রেন্ড রিকোয়েস্ট অ্যাক্সেপ্ট: {from_user_id}")
            
            # ওয়েলকাম মেসেজ
            welcome = "ওয়ালাইকুম আসসালাম! 🤗 ফ্রেন্ড রিকোয়েস্ট অ্যাক্সেপ্ট করার জন্য ধন্যবাদ।\n\nআলহামদুলিল্লাহ আমি ভালো আছি। তোমার কেমন চলছে? দেখা হোক ভালো লাগার মতো ইনশাআল্লাহ!"
            
            self.send(
                Message(text=welcome),
                thread_id=from_user_id,
                thread_type=ThreadType.USER
            )
            
            logger.info(f"✅ ওয়েলকাম মেসেজ পাঠানো হয়েছে: {from_user_id}")
            
        except Exception as e:
            logger.error(f"❌ ফ্রেন্ড রিকোয়েস্ট হ্যান্ডেল করতে সমস্যা: {e}")
    
    def monitor_new_friends(self):
        """
        নতুন ফ্রেন্ড মনিটর করে (ব্যাকগ্রাউন্ডে চলে)
        """
        while True:
            try:
                # কারেন্ট ফ্রেন্ড লিস্ট
                current = self.fetch_all_friends()
                current_ids = [f.uid for f in current]
                
                # নতুন ফ্রেন্ড খুঁজে বের করো
                new_ids = set(current_ids) - set(self.friends_list)
                
                if new_ids:
                    logger.info(f"🎉 {len(new_ids)} টি নতুন ফ্রেন্ড পাওয়া গেছে!")
                    
                    for friend_id in new_ids:
                        friend = next((f for f in current if f.uid == friend_id), None)
                        if friend:
                            welcome = f"আসসালামু আলাইকুম {friend.name}! ফ্রেন্ড লিস্টে যুক্ত হওয়ায় ধন্যবাদ। দেখা হোক ভালো লাগার মতো ইনশাআল্লাহ! 🤝"
                            
                            self.send(
                                Message(text=welcome),
                                thread_id=friend_id,
                                thread_type=ThreadType.USER
                            )
                            
                            logger.info(f"✅ নতুন ফ্রেন্ড {friend.name} কে সালাম পাঠানো হয়েছে")
                    
                    # লিস্ট আপডেট
                    self.friends_list = current_ids
                    self.save_friends_list()
                
            except Exception as e:
                logger.error(f"❌ ফ্রেন্ড মনিটরিং এ সমস্যা: {e}")
            
            # প্রতি ৬ ঘণ্টা পর পর চেক
            time.sleep(6 * 3600)
    
    def start_background_tasks(self):
        """
        ব্যাকগ্রাউন্ড টাস্ক শুরু করে
        """
        # নতুন ফ্রেন্ড মনিটর থ্রেড
        friend_thread = threading.Thread(target=self.monitor_new_friends, daemon=True)
        friend_thread.start()
        logger.info("🚀 ব্যাকগ্রাউন্ড টাস্ক শুরু হয়েছে")
    
    def get_stats(self):
        """
        বট স্ট্যাটাস রিটার্ন করে
        """
        uptime = datetime.now() - self.start_time
        hours = uptime.total_seconds() / 3600
        
        return {
            'uptime_hours': round(hours, 1),
            'messages_processed': self.message_count,
            'friends_count': len(self.friends_list),
            'logged_in': self.isLoggedIn(),
            'user_id': self.uid
        }