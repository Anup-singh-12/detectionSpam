import unittest
import os
import json
from modules.text_analyzer import TextAnalyzer
from modules.url_analyzer import URLAnalyzer
from modules.metadata_analyzer import MetadataAnalyzer
from app import app, text_analyzer

class TestSpamDetectionSystem(unittest.TestCase):
    def setUp(self):
        # We can use the default test analyzers
        self.text_an = TextAnalyzer()
        self.url_an = URLAnalyzer()
        self.meta_an = MetadataAnalyzer()
        
        # Configure app for testing
        app.config['TESTING'] = True
        self.client = app.test_client()

    def test_text_analyzer_heuristics(self):
        # Text with heavy capitalization and exclamation marks
        spam_text = "CONGRATULATIONS!!! YOU WON A FREE WALMART GIFT CARD! CLICK IMMEDIATELY!"
        result = self.text_an.analyze(spam_text, channel="email")
        self.assertTrue(result["is_spam"], "Spam text should be classified as spam")
        self.assertGreater(result["score"], 0.45)
        
        # Clean conversational text
        ham_text = "Hey Bob, are we still meeting up for lunch today at the usual place? Let me know."
        result = self.text_an.analyze(ham_text, channel="email")
        self.assertFalse(result["is_spam"], "Conversational text should be classified as ham")
        self.assertLess(result["score"], 0.45)

    def test_text_analyzer_entropy_obfuscation(self):
        # Text with obfuscated words (f.r.e.e)
        obfuscated_text = "Get your f.r.e.e c-a-s-h today!"
        result = self.text_an.analyze(obfuscated_text)
        triggers = [t["type"] for t in result["heuristics"]["triggers"]]
        self.assertIn("OBFUSCATED_WORDS", triggers)

    def test_url_analyzer(self):
        # Test spammy TLD and subdomains
        spam_url = "http://paypal.verify.login.secure-update.xyz/signin"
        result = self.url_an.analyze(spam_url, check_redirects=False)
        self.assertTrue(result["is_spam"])
        
        # Verify specific triggers are tripped
        trigger_types = [t["type"] for t in result["triggers"]]
        self.assertIn("SPAMMY_TLD", trigger_types)
        self.assertIn("EXCESSIVE_SUBDOMAINS", trigger_types)
        self.assertIn("TRADEMARK_SPOOFING", trigger_types)

        # Test IP address domain
        ip_url = "http://192.168.0.1/verify"
        result = self.url_an.analyze(ip_url, check_redirects=False)
        trigger_types = [t["type"] for t in result["triggers"]]
        self.assertIn("IP_ADDRESS_DOMAIN", trigger_types)

    def test_metadata_analyzer_email(self):
        # Test failed SPF and spoofed display name
        headers = "Received-SPF: fail\nFrom: \"Amazon Security Alert\" <hackers@gmail.com>\nAuthentication-Results: dmarc=fail"
        result = self.meta_an.analyze("email", headers)
        self.assertTrue(result["is_spam"])
        
        trigger_types = [t["type"] for t in result["triggers"]]
        self.assertIn("SPF_FAIL", trigger_types)
        self.assertIn("DMARC_FAIL", trigger_types)
        self.assertIn("SENDER_SPOOFING", trigger_types)

    def test_metadata_analyzer_sms(self):
        # Message frequency spam profile
        sms_meta = {
            "sender_verified": False,
            "send_frequency_per_min": 15,
            "is_known_contact": False,
            "interaction_history_count": 0,
            "message_hour": 3
        }
        result = self.meta_an.analyze("sms", sms_meta)
        self.assertTrue(result["is_spam"])
        
        trigger_types = [t["type"] for t in result["triggers"]]
        self.assertIn("HIGH_FREQUENCY_MESSAGES", trigger_types)
        self.assertIn("UNKNOWN_CONTACT", trigger_types)
        self.assertIn("LATE_NIGHT_SEND", trigger_types)

    def test_metadata_analyzer_social(self):
        # Social follow-bot profile
        social_meta = {
            "account_age_days": 2,
            "followers_count": 5,
            "following_count": 1200,
            "engagement_to_views_ratio": 0.0001,
            "duplicate_posts_last_hour": 4
        }
        result = self.meta_an.analyze("social", social_meta)
        self.assertTrue(result["is_spam"])
        
        trigger_types = [t["type"] for t in result["triggers"]]
        self.assertIn("NEW_ACCOUNT", trigger_types)
        self.assertIn("FOLLOW_BOT_RATIO", trigger_types)
        self.assertIn("REPETITIVE_BROADCASTING", trigger_types)

    def test_api_classify(self):
        payload = {
            "channel": "email",
            "text": "Get rich quick! Invest in our cryptocurrency fund today for 200% returns.",
            "url": "http://crypto-doubler-scam.xyz/join"
        }
        response = self.client.post('/api/classify', json=payload)
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertTrue(data["is_spam"])
        self.assertGreaterEqual(data["score"], 0.45)
        self.assertIn("details", data)

    def test_api_stats(self):
        response = self.client.get('/api/stats')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn("session", data)
        self.assertIn("corpus", data)
        self.assertIn("system", data)

    def test_api_train(self):
        payload = {
            "text": "This is a brand new custom safe ham text sentence for test purposes.",
            "label": "ham",
            "channel": "email"
        }
        response = self.client.post('/api/train', json=payload)
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertTrue(data["success"])

if __name__ == '__main__':
    unittest.main()
