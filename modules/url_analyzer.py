import re
from urllib.parse import urlparse
import requests

class URLAnalyzer:
    def __init__(self):
        # Known spammy TLDs
        self.spam_tlds = {
            "xyz", "top", "click", "club", "loan", "work", "gq", "cf", "ml", 
            "ga", "buzz", "fit", "gdn", "date", "icu", "vip", "download", 
            "racing", "win", "bid", "stream", "men", "review", "party", "webcam"
        }
        
        # Known URL shorteners
        self.shorteners = {
            "bit.ly", "tinyurl.com", "t.co", "ow.ly", "rebrand.ly", "is.gd", 
            "buff.ly", "adf.ly", "bit.do", "lnkd.in", "db.tt", "qr.ae", "goo.gl",
            "t.ly", "shorturl.at", "tiny.cc", "cutt.ly"
        }
        
        # Keywords often used in phishing/spam URLs
        self.phishing_keywords = [
            "login", "signin", "secure", "verify", "verification", "banking", 
            "paypal", "netflix", "amazon", "apple", "google", "microsoft", 
            "update-billing", "account-verify", "reset-password", "giftcard",
            "free-prize", "claim-reward", "support-billing"
        ]

        # Standard safe domains that might contain phishing keywords as subdomains but are legitimate
        self.whitelist_domains = {
            "paypal.com", "netflix.com", "amazon.com", "apple.com", "google.com", 
            "microsoft.com", "github.com", "gitlab.com", "bitbucket.org"
        }

    def clean_url(self, url):
        """Pre-process and clean the URL string, adding a schema if missing."""
        if not url:
            return ""
        url = url.strip()
        if not re.match(r'^https?://', url, re.IGNORECASE):
            url = "http://" + url
        return url

    def extract_urls(self, text):
        """Extract all URLs from a block of text."""
        if not text:
            return []
        # Find raw URLs
        pattern = r'(https?://[^\s<>"]+|www\.[^\s<>"]+|[a-zA-Z0-9.-]+\.[a-zA-Z]{2,6}(?:/[^\s<>"]*)?)'
        found = re.findall(pattern, text)
        cleaned = []
        for f in found:
            # Clean punctuation from end of URL (e.g., periods, commas)
            f_cleaned = re.sub(r'[\.,\?!;:\)\]"\'\s]+$', '', f)
            if '.' in f_cleaned and len(f_cleaned.split('.')[-1]) >= 2:
                cleaned.append(self.clean_url(f_cleaned))
        return list(set(cleaned))

    def follow_redirects(self, url, max_redirects=4):
        """Follow redirects of a URL and trace the domain chain."""
        url = self.clean_url(url)
        chain = [url]
        try:
            # We use a short timeout of 2.0s to avoid blocking the main server
            session = requests.Session()
            session.max_redirects = max_redirects
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            
            response = session.get(url, headers=headers, timeout=2.5, allow_redirects=True)
            for resp in response.history:
                chain.append(resp.url)
            if response.url not in chain:
                chain.append(response.url)
        except Exception as e:
            # Log failure but continue with what we have
            # Frequently, spam links will be dead, which itself can be suspicious
            pass
        return chain

    def calculate_entropy(self, text):
        """Calculate Shannon entropy to check for random strings in URLs."""
        import math
        if not text:
            return 0.0
        entropy = 0.0
        total_len = len(text)
        counts = {}
        for char in text:
            counts[char] = counts.get(char, 0) + 1
        for char, count in counts.items():
            p = count / total_len
            entropy -= p * math.log2(p)
        return entropy

    def analyze_single_url(self, url):
        """Analyze a single URL and return a risk score and detailed triggers."""
        url = self.clean_url(url)
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        path = parsed.path.lower()
        
        # Strip port numbers from domain if present
        if ':' in domain:
            domain = domain.split(':')[0]
            
        triggers = []
        risk_score = 0.0
        
        if not domain:
            return {
                "url": url,
                "domain": "",
                "risk_score": 0.0,
                "is_suspicious": False,
                "triggers": []
            }
            
        # 1. Shortener Check
        if domain in self.shorteners or any(domain.endswith("." + s) for s in self.shorteners):
            trigger_score = 0.35
            risk_score += trigger_score
            triggers.append({
                "type": "URL_SHORTENER",
                "description": f"URL uses a known shortener service ({domain}) to hide destination",
                "weight": trigger_score
            })
            
        # 2. Spammy TLD Check
        tld = domain.split('.')[-1]
        if tld in self.spam_tlds:
            trigger_score = 0.25
            risk_score += trigger_score
            triggers.append({
                "type": "SPAMMY_TLD",
                "description": f"URL uses a top-level domain frequently associated with spam (.{tld})",
                "weight": trigger_score
            })
            
        # 3. Subdomain Count Check (e.g. paypal.login.verify.domain.com)
        subdomains = domain.split('.')
        # Exclude 'www' or empty/short segments
        active_subdomains = [s for s in subdomains[:-2] if s and s != 'www']
        if len(active_subdomains) >= 3:
            trigger_score = min(0.3, len(active_subdomains) * 0.08)
            risk_score += trigger_score
            triggers.append({
                "type": "EXCESSIVE_SUBDOMAINS",
                "description": f"Suspicious subdomain depth ({len(active_subdomains)} levels: {', '.join(active_subdomains)})",
                "weight": trigger_score
            })
            
        # 4. IP Address Check
        # Check if domain matches an IP address structure (e.g. 192.168.1.1)
        is_ip = re.match(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$', domain)
        if is_ip:
            trigger_score = 0.45
            risk_score += trigger_score
            triggers.append({
                "type": "IP_ADDRESS_DOMAIN",
                "description": "URL uses a raw IP address instead of a domain name",
                "weight": trigger_score
            })
            
        # 5. Phishing Keywords in Non-Official Domains
        # If the domain is not in the whitelist, check if it contains a whitelisted trademark
        # e.g., 'paypal-security-update.com' or 'netflix-account.cf'
        matched_brands = []
        for brand in ["paypal", "netflix", "amazon", "apple", "google", "microsoft", "chase", "bankofamerica", "wellsfargo"]:
            if brand in domain:
                # Check if it's the actual domain. e.g., brand is 'paypal', official is 'paypal.com' or 'paypal.net'
                is_official = False
                for whitelist in self.whitelist_domains:
                    if domain == whitelist or domain.endswith("." + whitelist):
                        is_official = True
                        break
                if not is_official:
                    matched_brands.append(brand)
                    
        if matched_brands:
            trigger_score = 0.45
            risk_score += trigger_score
            triggers.append({
                "type": "TRADEMARK_SPOOFING",
                "description": f"Domain spoofing: URL mentions trusted brand '{', '.join(matched_brands)}' but is hosted on an unofficial domain ({domain})",
                "weight": trigger_score
            })
            
        # 6. Generic Phishing Keywords in path or subdomain
        matched_keywords = []
        for kw in self.phishing_keywords:
            # Search in subdomains or path, but exclude official domains from matching simple terms
            if kw in path or (kw in domain and domain not in self.whitelist_domains):
                matched_keywords.append(kw)
                
        if matched_keywords:
            trigger_score = min(0.3, len(matched_keywords) * 0.1)
            risk_score += trigger_score
            triggers.append({
                "type": "PHISHING_KEYWORDS_IN_URL",
                "description": f"Contains security or promotional urgency terms: {', '.join(matched_keywords)}",
                "weight": trigger_score
            })
            
        # 7. URL Length Check
        if len(url) > 90:
            trigger_score = min(0.15, (len(url) - 90) * 0.002)
            risk_score += trigger_score
            triggers.append({
                "type": "LONG_URL",
                "description": f"URL is unusually long ({len(url)} chars), common in tracking/stealth URLs",
                "weight": trigger_score
            })
            
        # 8. Domain Entropy Check (to detect DGA - Domain Generation Algorithms)
        # Standard domains have lower entropy (e.g. google.com ~ 2.8). Random strings have high.
        # Check only the second-level domain name (e.g. 'a8x9d2k1' in 'a8x9d2k1.xyz')
        sld = subdomains[-2] if len(subdomains) >= 2 else domain
        entropy = self.calculate_entropy(sld)
        if entropy > 4.0 and len(sld) > 8:
            trigger_score = 0.2
            risk_score += trigger_score
            triggers.append({
                "type": "HIGH_ENTROPY_DOMAIN",
                "description": f"Domain name '{sld}' has high randomness ({entropy:.2f}), suggesting algorithmic generation",
                "weight": trigger_score
            })
            
        # 9. HTTPS Check
        if parsed.scheme == "http":
            trigger_score = 0.15
            risk_score += trigger_score
            triggers.append({
                "type": "INSECURE_PROTOCOL",
                "description": "URL uses insecure HTTP protocol instead of secure HTTPS",
                "weight": trigger_score
            })
            
        risk_score = min(0.99, risk_score)
        
        return {
            "url": url,
            "domain": domain,
            "risk_score": round(risk_score, 3),
            "is_suspicious": risk_score >= 0.45,
            "triggers": triggers
        }

    def analyze(self, url, check_redirects=True):
        """Trace redirects and analyze all URLs in the chain."""
        if not url:
            return {
                "score": 0.0,
                "is_spam": False,
                "chain": [],
                "explanation": "No URL provided."
            }
            
        url = self.clean_url(url)
        
        # Follow redirects if requested
        if check_redirects:
            chain = self.follow_redirects(url)
        else:
            chain = [url]
            
        chain_results = []
        max_risk = 0.0
        all_triggers = []
        
        for idx, step_url in enumerate(chain):
            analysis = self.analyze_single_url(step_url)
            analysis["step"] = idx
            chain_results.append(analysis)
            
            if analysis["risk_score"] > max_risk:
                max_risk = analysis["risk_score"]
            
            # Aggregate triggers with steps
            for trigger in analysis["triggers"]:
                agg_trigger = trigger.copy()
                agg_trigger["step"] = idx
                agg_trigger["url"] = step_url
                all_triggers.append(agg_trigger)
                
        # If the redirect chain itself is long, add a risk factor
        if len(chain) >= 3:
            redirect_risk = min(0.2, (len(chain) - 2) * 0.08)
            max_risk += redirect_risk
            all_triggers.append({
                "type": "EXCESSIVE_REDIRECTS",
                "description": f"URL redirection chain has {len(chain)} hops, which is typical of affiliate/malicious spam",
                "weight": redirect_risk,
                "step": len(chain) - 1,
                "url": chain[-1]
            })
            
        max_risk = min(0.99, max_risk)
        
        # Select explanation
        if max_risk >= 0.45:
            explanation = f"URL flagged as high risk ({max_risk:.1%}). "
            if len(chain) > 1:
                explanation += f"Redirect chain terminates at suspicious domain '{chain_results[-1]['domain']}'."
            else:
                susp_types = [t["type"] for t in all_triggers]
                explanation += f"Triggers tripped: {', '.join(set(susp_types))}."
        else:
            explanation = "URL checks passed. No high-risk characteristics detected."
            
        return {
            "score": round(max_risk, 3),
            "is_spam": max_risk >= 0.45,
            "chain": chain_results,
            "triggers": all_triggers,
            "explanation": explanation
        }

if __name__ == "__main__":
    # Test
    analyzer = URLAnalyzer()
    res = analyzer.analyze("http://paypal.verify.billing-update.xyz/login")
    print(res)
