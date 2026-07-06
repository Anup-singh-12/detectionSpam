import re
from datetime import datetime

class MetadataAnalyzer:
    def __init__(self):
        # Suspicious email user agents/mailers
        self.suspicious_mailers = [
            "phpmailer", "directmail", "bulkmail", "sendgrid", "mailchimp", 
            "massmail", "advmailer", "floodmailer", "groupmail"
        ]

    def analyze_email_headers(self, headers_text):
        """Analyze raw email headers or a dictionary of headers."""
        if not headers_text:
            return {"score": 0.0, "triggers": []}
            
        triggers = []
        risk_score = 0.0
        
        # Convert raw text headers to dictionary if it's text
        headers = {}
        if isinstance(headers_text, str):
            lines = headers_text.split('\n')
            current_header = None
            for line in lines:
                if not line.strip():
                    continue
                # Handle header folding (lines starting with space/tab)
                if line[0].isspace() and current_header:
                    headers[current_header] += " " + line.strip()
                elif ':' in line:
                    parts = line.split(':', 1)
                    key = parts[0].strip().lower()
                    val = parts[1].strip()
                    headers[key] = val
                    current_header = key
        else:
            # Assume it's a dict
            headers = {k.lower(): v for k, v in headers_text.items()}
            
        if not headers:
            return {"score": 0.0, "triggers": []}
            
        # 1. SPF Check
        spf_header = headers.get('received-spf', '') or headers.get('authentication-results', '')
        if spf_header:
            spf_header_lower = spf_header.lower()
            if "fail" in spf_header_lower and "softfail" not in spf_header_lower:
                trigger_score = 0.35
                risk_score += trigger_score
                triggers.append({
                    "type": "SPF_FAIL",
                    "description": "SPF (Sender Policy Framework) check failed. Sender is unauthorized",
                    "weight": trigger_score
                })
            elif "softfail" in spf_header_lower:
                trigger_score = 0.15
                risk_score += trigger_score
                triggers.append({
                    "type": "SPF_SOFTFAIL",
                    "description": "SPF soft-failed. Domain authorization could not be verified",
                    "weight": trigger_score
                })
            elif "pass" in spf_header_lower:
                # Good indicator, reduce score slightly (up to -0.1)
                risk_score -= 0.1
        else:
            # Missing security authentication is a minor flag
            trigger_score = 0.1
            risk_score += trigger_score
            triggers.append({
                "type": "MISSING_SPF",
                "description": "No SPF authentication header found",
                "weight": trigger_score
            })
            
        # 2. DKIM / DMARC Check
        auth_results = headers.get('authentication-results', '') or headers.get('dmarc-filter', '')
        auth_lower = auth_results.lower()
        
        if auth_results:
            if "dkim=fail" in auth_lower:
                trigger_score = 0.3
                risk_score += trigger_score
                triggers.append({
                    "type": "DKIM_FAIL",
                    "description": "DKIM signature validation failed (email content may have been altered)",
                    "weight": trigger_score
                })
            if "dmarc=fail" in auth_lower:
                trigger_score = 0.35
                risk_score += trigger_score
                triggers.append({
                    "type": "DMARC_FAIL",
                    "description": "DMARC alignment failed. Email spoofing likely",
                    "weight": trigger_score
                })
        else:
            # Missing DKIM signature
            dkim_sig = headers.get('dkim-signature', '')
            if not dkim_sig:
                trigger_score = 0.08
                risk_score += trigger_score
                triggers.append({
                    "type": "MISSING_DKIM",
                    "description": "No DKIM signature found in headers",
                    "weight": trigger_score
                })

        # 3. Sender spoofing (Display Name vs. Sender Address)
        from_header = headers.get('from', '')
        if from_header:
            # Match formats like: "Brand Security" <spammer@gmail.com>
            match = re.match(r'"?([^"]*)"?\s*<([^>]+)>', from_header)
            if match:
                display_name = match.group(1).strip()
                email_address = match.group(2).strip()
                domain = email_address.split('@')[-1].lower() if '@' in email_address else ''
                
                # Check if display name mentions common brands
                brands = ["paypal", "netflix", "amazon", "apple", "google", "microsoft", "chase", "bank", "support"]
                display_lower = display_name.lower()
                
                matched_brands = [b for b in brands if b in display_lower]
                if matched_brands:
                    # Is it from a legitimate domain?
                    is_legit = any(b in domain for b in matched_brands) or "gmail.com" in domain or "yahoo.com" in domain or "outlook.com" in domain
                    
                    # If display name mentions 'paypal' but domain is 'gmail.com' or some unknown site, flag it
                    if not is_legit or ("gmail.com" in domain and any(b in matched_brands for b in ["paypal", "netflix", "amazon", "chase"])):
                        trigger_score = 0.45
                        risk_score += trigger_score
                        triggers.append({
                            "type": "SENDER_SPOOFING",
                            "description": f"Display name spoofing: Sender name claims to be '{display_name}' but comes from domain '{domain}'",
                            "weight": trigger_score
                        })
                        
        # 4. Hop Analysis (Received headers count)
        received_headers = [k for k in headers.keys() if k == 'received']
        hops = len(received_headers)
        # Note: dict keys are unique, so we check if raw lines count received.
        # If we parsed from text, received headers might have been collected or overwritten.
        # Let's count them from raw text if possible.
        if isinstance(headers_text, str):
            hops = sum(1 for line in headers_text.split('\n') if line.lower().startswith('received:'))
            
        if hops >= 5:
            trigger_score = min(0.2, (hops - 4) * 0.05)
            risk_score += trigger_score
            triggers.append({
                "type": "EXCESSIVE_HOPS",
                "description": f"High relay hops count ({hops} Received steps), suggesting routing obscuration",
                "weight": trigger_score
            })
            
        # 5. X-Mailer / User-Agent checks
        x_mailer = headers.get('x-mailer', '') or headers.get('user-agent', '')
        if x_mailer:
            x_mailer_lower = x_mailer.lower()
            matched_mailers = [m for m in self.suspicious_mailers if m in x_mailer_lower]
            if matched_mailers:
                trigger_score = 0.25
                risk_score += trigger_score
                triggers.append({
                    "type": "SUSPICIOUS_MAILER",
                    "description": f"Email sent via automated/bulk mailing client ({x_mailer})",
                    "weight": trigger_score
                })
                
        # Bound score between 0 and 0.99
        risk_score = max(0.0, min(0.99, risk_score))
        return {
            "score": round(risk_score, 3),
            "triggers": triggers
        }

    def analyze_messaging_metadata(self, metadata):
        """Analyze messaging (SMS/Chat) metadata parameters.
        Parameters:
            - sender_verified (bool)
            - send_frequency_per_min (int/float)
            - is_known_contact (bool)
            - interaction_history_count (int)
            - message_hour (int, 0-23)
        """
        triggers = []
        risk_score = 0.0
        
        # 1. Verification status
        if not metadata.get("sender_verified", False):
            # Normal users are unverified, so this is a small baseline risk
            trigger_score = 0.08
            risk_score += trigger_score
            triggers.append({
                "type": "UNVERIFIED_SENDER",
                "description": "Message is from an unverified phone number or contact account",
                "weight": trigger_score
            })
            
        # 2. Sending Frequency (Spam bots send in rapid succession)
        freq = metadata.get("send_frequency_per_min", 0)
        if freq > 6:
            trigger_score = min(0.4, (freq - 5) * 0.08)
            risk_score += trigger_score
            triggers.append({
                "type": "HIGH_FREQUENCY_MESSAGES",
                "description": f"Sender is transmitting messages at an extremely high rate ({freq}/min)",
                "weight": trigger_score
            })
            
        # 3. Known Contact and History
        is_known = metadata.get("is_known_contact", False)
        history_count = metadata.get("interaction_history_count", 0)
        
        if not is_known:
            trigger_score = 0.15
            risk_score += trigger_score
            triggers.append({
                "type": "UNKNOWN_CONTACT",
                "description": "Sender is not in the recipient's address book",
                "weight": trigger_score
            })
            
            if history_count == 0:
                trigger_score = 0.15
                risk_score += trigger_score
                triggers.append({
                    "type": "NO_INTERACTION_HISTORY",
                    "description": "First-time communication from this sender",
                    "weight": trigger_score
                })
        else:
            # Reduces risk significantly if they are a known contact
            risk_score -= 0.25
            
        # 4. Message Time of Day (late night bulk broadcasts)
        hour = metadata.get("message_hour")
        if hour is None:
            # Default to current hour
            hour = datetime.now().hour
            
        if hour >= 23 or hour <= 4:
            trigger_score = 0.12
            risk_score += trigger_score
            triggers.append({
                "type": "LATE_NIGHT_SEND",
                "description": f"Message sent during off-hours ({hour:02d}:00), typical of automated campaigns",
                "weight": trigger_score
            })
            
        risk_score = max(0.0, min(0.99, risk_score))
        return {
            "score": round(risk_score, 3),
            "triggers": triggers
        }

    def analyze_social_metadata(self, metadata):
        """Analyze social media profile and post metadata.
        Parameters:
            - account_age_days (int)
            - followers_count (int)
            - following_count (int)
            - engagement_to_views_ratio (float)
            - duplicate_posts_last_hour (int)
        """
        triggers = []
        risk_score = 0.0
        
        # 1. Account Age
        age = metadata.get("account_age_days", 365)
        if age <= 7:
            trigger_score = 0.4
            risk_score += trigger_score
            triggers.append({
                "type": "NEW_ACCOUNT",
                "description": f"Account was recently created ({age} days ago)",
                "weight": trigger_score
            })
        elif age <= 30:
            trigger_score = 0.15
            risk_score += trigger_score
            triggers.append({
                "type": "RECENT_ACCOUNT",
                "description": f"Account is relatively new ({age} days ago)",
                "weight": trigger_score
            })
            
        # 2. Followers to Following Ratio (Spam bot follows thousands, has few followers)
        followers = metadata.get("followers_count", 100)
        following = metadata.get("following_count", 100)
        
        if following > 200 and followers < 25:
            trigger_score = 0.3
            risk_score += trigger_score
            triggers.append({
                "type": "FOLLOW_BOT_RATIO",
                "description": f"Abnormal follow-to-follower ratio (Following: {following}, Followers: {followers})",
                "weight": trigger_score
            })
        elif following > 0:
            ratio = followers / following
            if ratio < 0.05 and following > 500:
                trigger_score = 0.2
                risk_score += trigger_score
                triggers.append({
                    "type": "LOW_ENGAGEMENT_PROFILE",
                    "description": f"Low follower-to-following ratio ({ratio:.3f}) typical of follow-bots",
                    "weight": trigger_score
                })
                
        # 3. Engagement to Views Ratio (Spam posts get lots of bot impressions but no likes)
        # e.g., 2000 views, 0 likes
        engagement_ratio = metadata.get("engagement_to_views_ratio", 0.05)
        views = metadata.get("views_count", 0)
        if views > 500 and engagement_ratio < 0.001:
            trigger_score = 0.25
            risk_score += trigger_score
            triggers.append({
                "type": "SPAM_IMPRESSION_RATIO",
                "description": f"High views ({views}) but extremely low genuine engagement ratio ({engagement_ratio:.3%})",
                "weight": trigger_score
            })
            
        # 4. Duplicate Posts Check
        dups = metadata.get("duplicate_posts_last_hour", 0)
        if dups >= 3:
            trigger_score = min(0.45, dups * 0.12)
            risk_score += trigger_score
            triggers.append({
                "type": "REPETITIVE_BROADCASTING",
                "description": f"Sender posted duplicate text/links {dups} times in the last hour",
                "weight": trigger_score
            })
            
        risk_score = max(0.0, min(0.99, risk_score))
        return {
            "score": round(risk_score, 3),
            "triggers": triggers
        }

    def analyze(self, channel, metadata):
        """Unified entry point for metadata analysis."""
        if not metadata:
            return {
                "score": 0.0,
                "is_spam": False,
                "triggers": [],
                "explanation": "No metadata supplied."
            }

        # Convert JSON string to dictionary if applicable
        if isinstance(metadata, str) and channel in ["sms", "social"]:
            import json
            try:
                metadata = json.loads(metadata)
            except Exception:
                return {
                    "score": 0.0,
                    "is_spam": False,
                    "triggers": [],
                    "explanation": f"Malformed metadata JSON for channel '{channel}'."
                }

        if channel == "email":
            # Can be raw string headers or a dictionary
            result = self.analyze_email_headers(metadata)
        elif channel == "sms":
            result = self.analyze_messaging_metadata(metadata)
        elif channel == "social":
            result = self.analyze_social_metadata(metadata)
        else:
            return {
                "score": 0.0,
                "is_spam": False,
                "triggers": [],
                "explanation": f"Unknown channel '{channel}' for metadata analysis."
            }
            
        score = result["score"]
        is_spam = score >= 0.45
        
        if is_spam:
            explanation = f"Metadata profile matches spam signatures ({score:.1%} risk)."
        else:
            explanation = "Metadata patterns represent standard user profiles and routing."
            
        return {
            "score": score,
            "is_spam": is_spam,
            "triggers": result["triggers"],
            "explanation": explanation
        }

if __name__ == "__main__":
    # Test
    analyzer = MetadataAnalyzer()
    res = analyzer.analyze("email", "Received-SPF: fail\nFrom: \"Chase Alert\" <badguy@gmail.com>")
    print(res)
