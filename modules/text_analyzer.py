import re
import math
import os
import json

class TextAnalyzer:
    def __init__(self, dataset_path=None):
        if dataset_path is None:
            # Try to resolve relative to this file
            self.dataset_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'dataset.json')
        else:
            self.dataset_path = dataset_path
            
        self.load_model()
        
        # Heuristic keywords with categories and weights
        self.spam_keywords = {
            "urgency": {
                "keywords": ["urgent", "action required", "act now", "limited time", "expires tonight", "immediate attention", "last chance", "hurry"],
                "weight": 0.15
            },
            "financial_scam": {
                "keywords": ["crypto", "bitcoin", "btc", "get rich", "earn money", "work from home", "cash prize", "double your", "investment return", "make money", "refund", "tax rebate", "unpaid taxes", "no credit check"],
                "weight": 0.20
            },
            "gift_raffle": {
                "keywords": ["winner", "won", "gift card", "walmart gift", "amazon gift", "free entry", "raffle", "claim your prize", "congratulations", "selected"],
                "weight": 0.18
            },
            "credentials_phishing": {
                "keywords": ["verify your", "account locked", "suspicious activity", "reset password", "security alert", "confirm details", "login to", "update payment"],
                "weight": 0.22
            },
            "spam_promo": {
                "keywords": ["cheap", "rolex", "watches", "pills", "viagra", "enlarge", "natural pills", "discount 90%", "save 80%", "seo services", "buy followers"],
                "weight": 0.15
            },
            "adult": {
                "keywords": ["hot singles", "chat tonight", "adult dating", "hookups", "anonymous dating", "meet local girls"],
                "weight": 0.20
            }
        }

    def load_model(self):
        """Load the training dataset and build word counts."""
        self.word_counts = {"email": {"spam": {}, "ham": {}}, "sms": {"spam": {}, "ham": {}}, "social": {"spam": {}, "ham": {}}}
        self.total_docs = {"email": {"spam": 0, "ham": 0}, "sms": {"spam": 0, "ham": 0}, "social": {"spam": 0, "ham": 0}}
        self.vocabulary = {"email": set(), "sms": set(), "social": set()}
        
        if not os.path.exists(self.dataset_path):
            return
            
        try:
            with open(self.dataset_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
            for channel in ["email", "sms", "social"]:
                if channel not in data:
                    continue
                for label in ["spam", "ham"]:
                    texts = data[channel].get(label, [])
                    self.total_docs[channel][label] = len(texts)
                    for text in texts:
                        words = self._tokenize(text)
                        for word in words:
                            self.word_counts[channel][label][word] = self.word_counts[channel][label].get(word, 0) + 1
                            self.vocabulary[channel].add(word)
        except Exception as e:
            print(f"Error loading training dataset: {e}")

    def _tokenize(self, text):
        """Tokenize text into lowercase words, keeping symbols like $ and !."""
        if not text:
            return []
        # Convert to lowercase and find words/symbols
        text = text.lower()
        # Keep words, $, !, %
        tokens = re.findall(r'\b[a-z0-9\']+\b|[\$\!\%]', text)
        return tokens

    def add_training_example(self, channel, label, text):
        """Add a training example to the dataset and rebuild model."""
        if channel not in ["email", "sms", "social"] or label not in ["spam", "ham"]:
            return False
            
        try:
            data = {}
            if os.path.exists(self.dataset_path):
                with open(self.dataset_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
            
            if channel not in data:
                data[channel] = {"spam": [], "ham": []}
            if label not in data[channel]:
                data[channel][label] = []
                
            data[channel][label].append(text)
            
            # Create folder if not exists
            os.makedirs(os.path.dirname(self.dataset_path), exist_ok=True)
            with open(self.dataset_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
                
            # Reload counts
            self.load_model()
            return True
        except Exception as e:
            print(f"Error adding training example: {e}")
            return False

    def calculate_entropy(self, text):
        """Calculate Shannon entropy of the string to detect random character strings."""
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

    def detect_obfuscation(self, text):
        """Check for obfuscation techniques like f.r.e.e or c-a-s-h."""
        if not text:
            return []
            
        matches = []
        # Patterns like f.r.e.e, c-a-s-h, w*i*n
        obfuscated_patterns = [
            r'\b[a-zA-Z](?:[\.\-\*\_][a-zA-Z]){2,}\b'
        ]
        
        for pattern in obfuscated_patterns:
            found = re.findall(pattern, text)
            if found:
                matches.extend(found)
                
        return matches

    def check_heuristics(self, text):
        """Perform heuristic checks and return scores and triggers."""
        triggers = []
        heuristic_score = 0.0
        
        if not text:
            return {"score": 0.0, "triggers": []}
            
        # 1. Capitalization Ratio
        upper_letters = sum(1 for c in text if c.isupper())
        total_letters = sum(1 for c in text if c.isalpha())
        cap_ratio = (upper_letters / total_letters) if total_letters > 0 else 0
        
        if cap_ratio > 0.4 and len(text) > 20:
            trigger_score = min(0.15, (cap_ratio - 0.4) * 0.3)
            heuristic_score += trigger_score
            triggers.append({
                "type": "CAPITALIZATION_ANOMALY",
                "description": f"Excessive capitalization ({cap_ratio:.1%} of text)",
                "weight": trigger_score
            })
            
        # 2. Punctuation Density (specifically ! and $)
        excl_count = text.count('!')
        dollar_count = text.count('$')
        
        if excl_count >= 3:
            trigger_score = min(0.1, excl_count * 0.02)
            heuristic_score += trigger_score
            triggers.append({
                "type": "EXCESSIVE_EXCLAMATIONS",
                "description": f"High frequency of exclamation marks ({excl_count} found)",
                "weight": trigger_score
            })
            
        if dollar_count >= 2:
            trigger_score = min(0.12, dollar_count * 0.03)
            heuristic_score += trigger_score
            triggers.append({
                "type": "EXCESSIVE_CURRENCY_SYMBOLS",
                "description": f"Frequent currency symbols ({dollar_count} found)",
                "weight": trigger_score
            })
            
        # 3. Obfuscation
        obfuscated_words = self.detect_obfuscation(text)
        if obfuscated_words:
            trigger_score = min(0.2, len(obfuscated_words) * 0.1)
            heuristic_score += trigger_score
            triggers.append({
                "type": "OBFUSCATED_WORDS",
                "description": f"Detected obfuscated text: {', '.join(obfuscated_words)}",
                "weight": trigger_score
            })
            
        # 4. Entropy
        entropy = self.calculate_entropy(text)
        # Standard English text entropy is usually between 3.5 and 5.0. 
        # Very high entropy indicates randomized strings.
        if entropy > 5.2 and len(text) > 30:
            trigger_score = 0.1
            heuristic_score += trigger_score
            triggers.append({
                "type": "HIGH_ENTROPY_TEXT",
                "description": f"High character entropy ({entropy:.2f}), likely obfuscation or encoded characters",
                "weight": trigger_score
            })
            
        # 5. Keyword Matches
        text_lower = text.lower()
        matched_keywords = []
        for category, info in self.spam_keywords.items():
            cat_matches = []
            for kw in info["keywords"]:
                if kw in text_lower:
                    cat_matches.append(kw)
            if cat_matches:
                weight = info["weight"] * min(1.5, len(cat_matches) * 0.7)
                heuristic_score += weight
                matched_keywords.extend(cat_matches)
                triggers.append({
                    "type": f"KEYWORD_{category.upper()}",
                    "description": f"Spam keywords matched in category '{category}': {', '.join(cat_matches)}",
                    "weight": weight
                })
                
        return {
            "score": min(0.95, heuristic_score),
            "triggers": triggers
        }

    def predict_naive_bayes(self, text, channel):
        """Calculate the Naive Bayes probability that the text is spam."""
        if channel not in ["email", "sms", "social"]:
            channel = "email"
            
        # If dataset is empty, fall back to neutral
        spam_count = self.total_docs[channel]["spam"]
        ham_count = self.total_docs[channel]["ham"]
        total_docs = spam_count + ham_count
        
        if total_docs == 0:
            return 0.5
            
        # Prior probabilities
        p_spam = spam_count / total_docs
        p_ham = ham_count / total_docs
        
        # Tokenize text
        words = self._tokenize(text)
        if not words:
            return 0.5
            
        # Compute log likelihoods to prevent underflow
        # Log probability starts with prior
        log_prob_spam = math.log(p_spam if p_spam > 0 else 0.5)
        log_prob_ham = math.log(p_ham if p_ham > 0 else 0.5)
        
        # Vocabulary size for Laplace smoothing
        vocab_size = len(self.vocabulary[channel])
        
        # Total words in spam/ham classes
        total_words_spam = sum(self.word_counts[channel]["spam"].values())
        total_words_ham = sum(self.word_counts[channel]["ham"].values())
        
        for word in words:
            # Word counts in classes
            count_spam = self.word_counts[channel]["spam"].get(word, 0)
            count_ham = self.word_counts[channel]["ham"].get(word, 0)
            
            # Laplace smoothing formula: (count + 1) / (total_words + vocab_size)
            # Add a small floor to vocab size if zero
            v_size = max(1, vocab_size)
            prob_word_spam = (count_spam + 1) / (total_words_spam + v_size)
            prob_word_ham = (count_ham + 1) / (total_words_ham + v_size)
            
            log_prob_spam += math.log(prob_word_spam)
            log_prob_ham += math.log(prob_word_ham)
            
        # Convert back to probability
        # P(Spam|Text) = 1 / (1 + e^(log_ham - log_spam))
        try:
            diff = log_prob_ham - log_prob_spam
            # Bound diff to prevent overflow in exp
            diff = max(-100, min(100, diff))
            p_spam_given_text = 1.0 / (1.0 + math.exp(diff))
            return p_spam_given_text
        except OverflowError:
            return 1.0 if log_prob_spam > log_prob_ham else 0.0

    def analyze(self, text, channel="email"):
        """Perform full text analysis combining heuristics and Naive Bayes."""
        if not text or not text.strip():
            return {
                "score": 0.0,
                "is_spam": False,
                "confidence": 1.0,
                "heuristics": {"score": 0.0, "triggers": []},
                "bayes_prob": 0.5,
                "explanation": "No text provided."
            }
            
        heuristics_result = self.check_heuristics(text)
        bayes_prob = self.predict_naive_bayes(text, channel)
        
        # Combine scores
        # We give a 40% weight to Naive Bayes and 60% to Heuristics/Keywords.
        # This makes sure that even if the Bayes model has small training size, keywords carry good weight.
        combined_score = (heuristics_result["score"] * 0.6) + (bayes_prob * 0.4)
        
        is_spam = combined_score >= 0.5
        
        # Confidence reflects how close the score is to the extremes (0 or 1)
        confidence = abs(combined_score - 0.5) * 2.0
        
        # Generate clean explanation
        if is_spam:
            if bayes_prob > 0.8:
                explanation = "Highly similar to known spam patterns in the training corpus."
            elif heuristics_result["score"] > 0.5:
                explanation = f"Matches multiple heuristic spam indicators ({len(heuristics_result['triggers'])} triggers tripped)."
            else:
                explanation = "Classified as spam due to combined heuristic and statistical markers."
        else:
            explanation = "Shows typical characteristics of normal (ham) messages."
            
        return {
            "score": round(combined_score, 3),
            "is_spam": is_spam,
            "confidence": round(confidence, 3),
            "heuristics": heuristics_result,
            "bayes_prob": round(bayes_prob, 3),
            "explanation": explanation
        }

if __name__ == "__main__":
    # Quick test
    analyzer = TextAnalyzer()
    res = analyzer.analyze("Congratulations! You won a brand new iPhone. Click here immediately.")
    print(res)
