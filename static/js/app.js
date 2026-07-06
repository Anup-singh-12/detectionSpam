document.addEventListener('DOMContentLoaded', () => {
    // State Variables
    let activeChannel = 'email';
    let selectedImageFile = null;
    let streamInterval = null;
    let isStreaming = false;
    let googleClientId = localStorage.getItem('aegis_google_client_id') || '';
    let userSession = null;

    // UI Cache Elements
    const tabBtns = document.querySelectorAll('.tab-btn');
    const metaSections = document.querySelectorAll('.meta-section');
    const textInput = document.getElementById('text-input');
    const urlInput = document.getElementById('url-input');
    const imageInput = document.getElementById('image-input');
    const imageDropzone = document.getElementById('image-dropzone');
    const imagePreviewContainer = document.getElementById('image-preview-container');
    const imagePreview = document.getElementById('image-preview');
    const btnRemoveImg = document.getElementById('btn-remove-img');
    const dropzonePrompt = imageDropzone.querySelector('.dropzone-prompt');
    const scanForm = document.getElementById('scan-form');
    const btnSubmitScan = document.getElementById('btn-submit-scan');
    const btnClearAll = document.getElementById('btn-clear-all');

    // Auth, Navigation & Splash Cache Elements
    const publicNav = document.getElementById('public-nav');
    const splashScreen = document.getElementById('splash-screen');
    const splashProgress = document.getElementById('splash-progress');
    const splashStatus = document.getElementById('splash-status');
    
    // Page Containers
    const landingPage = document.getElementById('landing-page');
    const loginPage = document.getElementById('login-page');
    const signupPage = document.getElementById('signup-page');
    const appContainer = document.querySelector('.app-container');

    // User profile elements
    const userProfileWidget = document.getElementById('user-profile-widget');
    const userNameEl = document.getElementById('user-name');
    const userEmailEl = document.getElementById('user-email');
    const userAvatarImg = document.getElementById('user-avatar');
    const userAvatarFallback = document.getElementById('user-avatar-fallback');
    const btnSignout = document.getElementById('btn-signout');

    // Google Login elements
    const btnGoogleLoginSignin = document.getElementById('btn-google-login-signin');
    const btnGoogleLoginSignup = document.getElementById('btn-google-login-signup');

    // Form elements
    const credentialsLoginForm = document.getElementById('credentials-login-form');
    const credentialsSignupForm = document.getElementById('credentials-signup-form');
    const loginEmailInput = document.getElementById('login-email');
    const loginPasswordInput = document.getElementById('login-password');
    const signupNameInput = document.getElementById('signup-name');
    const signupEmailInput = document.getElementById('signup-email');
    const signupPasswordInput = document.getElementById('signup-password');
    const signupConfirmPasswordInput = null;

    // Optional user metadata elements (Removed for simplicity)
    const signupPasswordGroup = document.getElementById('signup-password-group');
    const signupConfirmPasswordGroup = null;

    // Alert Callouts
    const loginAuthAlert = document.getElementById('login-auth-alert');
    const loginAuthAlertMessage = document.getElementById('login-auth-alert-message');
    const signupAuthAlert = document.getElementById('signup-auth-alert');
    const signupAuthAlertMessage = document.getElementById('signup-auth-alert-message');

    // GIS Config panel elements
    const btnToggleConfig = document.getElementById('btn-toggle-config');
    const googleConfigPanel = document.getElementById('google-config-panel');
    const googleClientIdInput = document.getElementById('google-client-id');
    const btnApplyClientId = document.getElementById('btn-apply-client-id');
    const btnResetClientId = document.getElementById('btn-reset-client-id');

    // Results Elements
    const resultsPlaceholder = document.getElementById('results-placeholder');
    const resultsContentArea = document.getElementById('results-content-area');
    const resultStatusBadge = document.getElementById('result-status-badge');
    const scoreText = document.getElementById('score-text');
    const scoreRingBar = document.getElementById('score-ring-bar');
    const resultVerdict = document.getElementById('result-verdict');
    const resultExplanation = document.getElementById('result-explanation');
    const triggersList = document.getElementById('triggers-list-element');
    const ocrResultsSection = document.getElementById('ocr-results-section');
    const valOcrText = document.getElementById('val-ocr-text');
    const redirectResultsSection = document.getElementById('redirect-results-section');
    const valRedirectChain = document.getElementById('val-redirect-chain');

    // Breakdown progress bars
    const progressTextScore = document.getElementById('progress-text-score');
    const valTextScore = document.getElementById('val-text-score');
    const progressUrlScore = document.getElementById('progress-url-score');
    const valUrlScore = document.getElementById('val-url-score');
    const progressImageScore = document.getElementById('progress-image-score');
    const valImageScore = document.getElementById('val-image-score');
    const progressMetaScore = document.getElementById('progress-meta-score');
    const valMetaScore = document.getElementById('val-meta-score');

    // Simulator Elements
    const btnStreamPlay = document.getElementById('btn-stream-play');
    const btnStreamSingle = document.getElementById('btn-stream-single');
    const binHamCount = document.getElementById('bin-ham-count');
    const binSpamCount = document.getElementById('bin-spam-count');
    const streamFeedList = document.getElementById('stream-feed-list');
    const feedEmpty = document.getElementById('feed-empty');

    // Training elements
    const trainForm = document.getElementById('train-form');
    const trainText = document.getElementById('train-text');
    const trainChannel = document.getElementById('train-channel');
    const trainLabel = document.getElementById('train-label');
    const btnSubmitTrain = document.getElementById('btn-submit-train');

    // Email headers / Metadata Inputs
    const emailHeadersInput = document.getElementById('email-headers-input');
    const btnFillHeaders = document.getElementById('btn-fill-headers');
    const btnLoadSample = document.getElementById('btn-load-sample');

    // SMS slider elements
    const smsFrequency = document.getElementById('sms-frequency');
    const valSmsFrequency = document.getElementById('val-sms-frequency');
    const smsHistory = document.getElementById('sms-history');
    const valSmsHistory = document.getElementById('val-sms-history');
    const smsHour = document.getElementById('sms-hour');
    const valSmsHour = document.getElementById('val-sms-hour');
    const smsSenderVerified = document.getElementById('sms-sender-verified');
    const smsKnownContact = document.getElementById('sms-known-contact');

    // Social slider elements
    const socialAge = document.getElementById('social-age');
    const valSocialAge = document.getElementById('val-social-age');
    const socialEngagement = document.getElementById('social-engagement');
    const valSocialEngagement = document.getElementById('val-social-engagement');
    const socialFollowers = document.getElementById('social-followers');
    const socialFollowing = document.getElementById('social-following');
    const socialDuplicates = document.getElementById('social-duplicates');

    // Spam samples data for load button
    const spamSamples = {
        email: [
            {
                text: "Subject: URGENT: Verification Required for Netflix Account\n\nDear Member,\n\nWe detected suspicious login activity on your Netflix account from an IP address in Russia. To safeguard your profile, your account has been temporarily locked.\n\nYou must verify your payment details within 24 hours, or your subscription will be permanently suspended.\n\nClick the link below to verify now:\nhttp://netflix-security-update.xyz/login",
                url: "http://netflix-security-update.xyz/login",
                headers: "Received-SPF: fail\nFrom: \"Netflix Support\" <billing-alert-99@gmail.com>\nAuthentication-Results: dmarc=fail; dkim=fail\nSubject: URGENT: Verification Required"
            },
            {
                text: "Subject: WINNER! You won a $1000 Walmart Gift Card!\n\nCongratulations! You have been selected as the grand prize winner of our summer sweepstakes. You are receiving a FREE $1,000 Walmart Gift Card.\n\nOnly 5 prizes left. Act now to claim your code!\n\nVerify details here:\nhttp://bit.ly/walmart-winner-card",
                url: "http://bit.ly/walmart-winner-card",
                headers: "Received-SPF: softfail\nFrom: \"Walmart Rewards\" <promo-desk@win-now.top>\nAuthentication-Results: spf=softfail\nSubject: WINNER! You won a $1000 Walmart Gift Card!"
            }
        ],
        sms: [
            {
                text: "ALERT: Your USPS package cannot be delivered due to an incorrect street number. Please update details here: http://usps-redelivery.xyz/track",
                url: "http://usps-redelivery.xyz/track",
                frequency: 18,
                history: 0,
                hour: 3,
                verified: false,
                known: false
            },
            {
                text: "Hey! Double your BTC in 5 mins! Send any amount of Bitcoin to our verified address and receive double back immediately! Verified by blockchain: http://fast-crypto.xyz",
                url: "http://fast-crypto.xyz",
                frequency: 8,
                history: 2,
                hour: 23,
                verified: false,
                known: false
            }
        ],
        social: [
            {
                text: "MAKE $5000 A DAY from home! Absolutely no experience required. Sign up using the link in my bio or DM me for instant access. #crypto #wealth #workfromhome",
                url: "http://job-app.xyz/earn",
                age: 2,
                followers: 12,
                following: 1542,
                engagement: 0.0,
                duplicates: 6
            },
            {
                text: "Get free Twitter / X followers! 1000 followers in 10 minutes. Click link: http://socialboost.top/claim #growth #freefollowers",
                url: "http://socialboost.top/claim",
                age: 5,
                followers: 4,
                following: 432,
                engagement: 0.1,
                duplicates: 4
            }
        ]
    };

    // Live Stream Simulator Samples
    const simulatorSamples = [
        { channel: "email", text: "Hey Team, let's schedule the project demo for Friday at 3 PM. Let me know your availability.", isSpam: false },
        { channel: "email", text: "Urgent: Update your bank credentials immediately at http://chase-bank-verify.xyz/auth due to unauthorized attempts.", isSpam: true },
        { channel: "sms", text: "Your food delivery driver is arriving in 2 minutes. Code to buzz in is 4321.", isSpam: false },
        { channel: "sms", text: "CONGRATS! You won a free iPad! Claim now at http://bit.ly/ipad-winner-raffle before it expires.", isSpam: true },
        { channel: "social", text: "Stunning sunset today at the beach. Nature is beautiful. #sunset #beachlife", isSpam: false },
        { channel: "social", text: "Check out my profile for hot singles in your area looking for hookups! No credit card needed: http://adult-dating.top", isSpam: true },
        { channel: "email", text: "Hi, thanks for reaching out. We received your resume and would love to schedule a technical screening call.", isSpam: false },
        { channel: "sms", text: "Security code: 884732. Valid for 5 minutes. Do not share this with anyone.", isSpam: false }
    ];

    /* --- Event Listeners --- */

    // Tab buttons toggle
    tabBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            tabBtns.forEach(b => {
                b.classList.remove('active');
                b.setAttribute('aria-selected', 'false');
            });
            btn.classList.add('active');
            btn.setAttribute('aria-selected', 'true');

            activeChannel = btn.dataset.channel;

            // Toggle metadata panels
            metaSections.forEach(sec => sec.classList.remove('active'));
            document.getElementById(`meta-controls-${activeChannel}`).classList.add('active');
        });
    });

    // SMS Sliders Display
    smsFrequency.addEventListener('input', () => {
        valSmsFrequency.innerText = `${smsFrequency.value} msg`;
    });
    smsHistory.addEventListener('input', () => {
        valSmsHistory.innerText = `${smsHistory.value} messages`;
    });
    smsHour.addEventListener('input', () => {
        valSmsHour.innerText = `${smsHour.value.padStart(2, '0')}:00`;
    });

    // Social Sliders Display
    socialAge.addEventListener('input', () => {
        valSocialAge.innerText = `${socialAge.value} days`;
    });
    socialEngagement.addEventListener('input', () => {
        valSocialEngagement.innerText = `${parseFloat(socialEngagement.value).toFixed(1)}%`;
    });

    // Image Upload triggers
    imageDropzone.addEventListener('click', () => {
        if (!selectedImageFile) imageInput.click();
    });

    imageInput.addEventListener('change', (e) => {
        const file = e.target.files[0];
        handleSelectedImage(file);
    });

    // Drag and drop events
    imageDropzone.addEventListener('dragover', (e) => {
        e.preventDefault();
        imageDropzone.classList.add('dragover');
    });

    imageDropzone.addEventListener('dragleave', () => {
        imageDropzone.classList.remove('dragover');
    });

    imageDropzone.addEventListener('drop', (e) => {
        e.preventDefault();
        imageDropzone.classList.remove('dragover');
        const file = e.dataTransfer.files[0];
        handleSelectedImage(file);
    });

    // Remove Image button
    btnRemoveImg.addEventListener('click', (e) => {
        e.stopPropagation(); // Avoid triggering dropzone click
        selectedImageFile = null;
        imageInput.value = '';
        imagePreview.src = '#';
        imagePreviewContainer.classList.add('hidden');
        dropzonePrompt.classList.remove('hidden');
        showToast("Image removed", "info");
    });

    // Load Header Demo
    btnFillHeaders.addEventListener('click', () => {
        emailHeadersInput.value = `Received-SPF: fail (google.com: domain of support@bank-security-alert.xyz does not designate 209.85.220.41 as permitted sender)
From: "PayPal Account Security" <verify-security@bank-security-alert.xyz>
To: user@gmail.com
Subject: Action Required: Account Suspended
Authentication-Results: mx.google.com; spf=fail; dkim=fail; dmarc=fail
X-Mailer: PHPMailer 6.0.7 (https://github.com/PHPMailer/PHPMailer)
Received: from mail-sor-f41.google.com (mail-sor-f41.google.com. [209.85.220.41]) by mx.google.com
Received: from forwarding-relay.net by mail-sor-f41.google.com
Received: from compromised-server.xyz by forwarding-relay.net`;
        showToast("SMTP header template loaded", "info");
    });

    // Load Spam Sample Button
    btnLoadSample.addEventListener('click', () => {
        const samples = spamSamples[activeChannel];
        if (!samples) return;

        // Grab a random sample
        const randIndex = Math.floor(Math.random() * samples.length);
        const sample = samples[randIndex];

        textInput.value = sample.text;
        urlInput.value = sample.url;

        // Channel specific updates
        if (activeChannel === 'email') {
            emailHeadersInput.value = sample.headers;
        } else if (activeChannel === 'sms') {
            smsFrequency.value = sample.frequency;
            valSmsFrequency.innerText = `${sample.frequency} msg`;
            smsHistory.value = sample.history;
            valSmsHistory.innerText = `${sample.history} messages`;
            smsHour.value = sample.hour;
            valSmsHour.innerText = `${sample.hour.toString().padStart(2, '0')}:00`;
            smsSenderVerified.checked = sample.verified;
            smsKnownContact.checked = sample.known;
        } else if (activeChannel === 'social') {
            socialAge.value = sample.age;
            valSocialAge.innerText = `${sample.age} days`;
            socialFollowers.value = sample.followers;
            socialFollowing.value = sample.following;
            socialEngagement.value = sample.engagement * 100;
            valSocialEngagement.innerText = `${(sample.engagement * 100).toFixed(1)}%`;
            socialDuplicates.value = sample.duplicates;
        }
        showToast(`Loaded ${activeChannel} spam sample`, "info");
    });

    // Form Reset
    btnClearAll.addEventListener('click', () => {
        scanForm.reset();
        textInput.value = '';
        urlInput.value = '';
        emailHeadersInput.value = '';

        // Reset Sliders displaying text
        valSmsFrequency.innerText = '1 msg';
        valSmsHistory.innerText = '0 messages';
        valSmsHour.innerText = '12:00';
        valSocialAge.innerText = '365 days';
        valSocialEngagement.innerText = '5.0%';

        // Reset image if selected
        if (selectedImageFile) {
            btnRemoveImg.click();
        }

        // Return to placeholder results
        resultsPlaceholder.classList.remove('hidden');
        resultsContentArea.classList.add('hidden');
        resultStatusBadge.classList.add('hidden');

        showToast("Form cleared", "info");
    });

    // Scan Submit Form
    scanForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        // UI Visual Loading state
        const btnContent = btnSubmitScan.querySelector('.btn-content');
        const spinner = btnSubmitScan.querySelector('.spinner');
        btnContent.classList.add('hidden');
        spinner.classList.remove('hidden');
        btnSubmitScan.disabled = true;

        try {
            // Build multipart request
            const formData = new FormData();
            formData.append('channel', activeChannel);
            formData.append('text', textInput.value);
            formData.append('url', urlInput.value);

            // Build Metadata structure
            let metadataVal = "";
            if (activeChannel === 'email') {
                metadataVal = emailHeadersInput.value;
            } else if (activeChannel === 'sms') {
                metadataVal = JSON.stringify({
                    sender_verified: smsSenderVerified.checked,
                    send_frequency_per_min: parseInt(smsFrequency.value),
                    is_known_contact: smsKnownContact.checked,
                    interaction_history_count: parseInt(smsHistory.value),
                    message_hour: parseInt(smsHour.value)
                });
            } else if (activeChannel === 'social') {
                metadataVal = JSON.stringify({
                    account_age_days: parseInt(socialAge.value),
                    followers_count: parseInt(socialFollowers.value),
                    following_count: parseInt(socialFollowing.value),
                    engagement_to_views_ratio: parseFloat(socialEngagement.value) / 100.0,
                    duplicate_posts_last_hour: parseInt(socialDuplicates.value)
                });
            }
            formData.append('metadata', metadataVal);

            if (selectedImageFile) {
                formData.append('image', selectedImageFile);
            }

            const response = await fetch('/api/classify', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) throw new Error("Server error during scanning");

            const result = await response.json();
            renderScanResults(result);
            showToast("Content analyzed successfully!", "success");

            // Refresh core counters
            loadStats();

        } catch (err) {
            console.error(err);
            showToast(`Analysis failed: ${err.message}`, "error");
        } finally {
            // Restore visual button state
            btnContent.classList.remove('hidden');
            spinner.classList.add('hidden');
            btnSubmitScan.disabled = false;
        }
    });

    // Simulator Play/Pause
    btnStreamPlay.addEventListener('click', () => {
        if (isStreaming) {
            clearInterval(streamInterval);
            btnStreamPlay.innerHTML = '<i class="fa-solid fa-play"></i>';
            btnStreamPlay.classList.remove('active');
            isStreaming = false;
            showToast("Simulator paused", "info");
        } else {
            btnStreamPlay.innerHTML = '<i class="fa-solid fa-pause"></i>';
            btnStreamPlay.classList.add('active');
            isStreaming = true;
            showToast("Simulator streaming started", "success");

            // Run instantly then set interval
            simulateFeedItem();
            streamInterval = setInterval(simulateFeedItem, 5000);
        }
    });

    // Simulator Single Inject
    btnStreamSingle.addEventListener('click', () => {
        simulateFeedItem();
        showToast("Injected simulated activity", "info");
    });

    // Training Form Submit
    trainForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const trainBtnContent = btnSubmitTrain.querySelector('.train-btn-content');
        const trainSpinner = btnSubmitTrain.querySelector('.train-spinner');

        trainBtnContent.classList.add('hidden');
        trainSpinner.classList.remove('hidden');
        btnSubmitTrain.disabled = true;

        try {
            const response = await fetch('/api/train', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    text: trainText.value,
                    label: trainLabel.value,
                    channel: trainChannel.value
                })
            });

            if (!response.ok) throw new Error("Failed to train model");

            const res = await response.json();
            if (res.success) {
                showToast("Core vocabulary expanded. Model updated!", "success");
                trainText.value = '';
                // Reload dashboard to see updated training numbers
                loadStats();
            } else {
                throw new Error(res.error);
            }
        } catch (err) {
            console.error(err);
            showToast(`Training failed: ${err.message}`, "error");
        } finally {
            trainBtnContent.classList.remove('hidden');
            trainSpinner.classList.add('hidden');
            btnSubmitTrain.disabled = false;
        }
    });

    /* --- Helper Functions --- */

    function handleSelectedImage(file) {
        if (!file) return;
        if (!file.type.startsWith('image/')) {
            showToast("Invalid file format. Please select an image", "error");
            return;
        }
        if (file.size > 5 * 1024 * 1024) {
            showToast("File is too large (max 5MB)", "error");
            return;
        }

        selectedImageFile = file;
        const reader = new FileReader();
        reader.onload = (e) => {
            imagePreview.src = e.target.result;
            imagePreviewContainer.classList.remove('hidden');
            dropzonePrompt.classList.add('hidden');
            showToast("Image loaded for OCR", "success");
        };
        reader.readAsDataURL(file);
    }

    function renderScanResults(data) {
        // Toggle panels
        resultsPlaceholder.classList.add('hidden');
        resultsContentArea.classList.remove('hidden');
        resultStatusBadge.classList.remove('hidden');

        // Verdict and Badge
        if (data.is_spam) {
            resultStatusBadge.className = "badge spam";
            resultStatusBadge.innerText = "SPAM / DANGER";
            resultVerdict.className = "assessment-verdict text-red";
            resultVerdict.innerText = `HIGH RISK THREAT (${(data.score * 100).toFixed(0)}%)`;
        } else {
            resultStatusBadge.className = "badge ham";
            resultStatusBadge.innerText = "CLEAN / HAM";
            resultVerdict.className = "assessment-verdict text-green";
            resultVerdict.innerText = `LOW RISK SAFE (${(data.score * 100).toFixed(0)}%)`;
        }

        resultExplanation.innerText = data.explanation;

        // Score Gauge circle animation
        scoreText.innerText = `${(data.score * 100).toFixed(0)}%`;
        const percentage = data.score;
        // Dashoffset calculation: stroke-dasharray is 440 (circumference). Offset moves it.
        const offset = 440 - (440 * percentage);
        scoreRingBar.style.strokeDashoffset = offset;

        // Color Ring according to risk
        if (percentage >= 0.75) {
            scoreRingBar.style.stroke = "var(--red-color)";
        } else if (percentage >= 0.45) {
            scoreRingBar.style.stroke = "orange";
        } else {
            scoreRingBar.style.stroke = "var(--green-color)";
        }

        // Render detailed progress bars
        // 1. Text
        if (data.details.text) {
            const score = data.details.text.score;
            progressTextScore.style.width = `${score * 100}%`;
            valTextScore.innerText = `${(score * 100).toFixed(0)}%`;
            setProgressColor(progressTextScore, score);
        } else {
            progressTextScore.style.width = '0%';
            valTextScore.innerText = 'N/A';
        }

        // 2. URL
        if (data.details.url) {
            const score = data.details.url.score;
            progressUrlScore.style.width = `${score * 100}%`;
            valUrlScore.innerText = `${(score * 100).toFixed(0)}%`;
            setProgressColor(progressUrlScore, score);
        } else {
            progressUrlScore.style.width = '0%';
            valUrlScore.innerText = 'N/A';
        }

        // 3. Image
        if (data.details.image) {
            const score = data.details.image.score;
            progressImageScore.style.width = `${score * 100}%`;
            valImageScore.innerText = `${(score * 100).toFixed(0)}%`;
            setProgressColor(progressImageScore, score);
        } else {
            progressImageScore.style.width = '0%';
            valImageScore.innerText = 'N/A';
        }

        // 4. Metadata
        if (data.details.metadata) {
            const score = data.details.metadata.score;
            progressMetaScore.style.width = `${score * 100}%`;
            valMetaScore.innerText = `${(score * 100).toFixed(0)}%`;
            setProgressColor(progressMetaScore, score);
        } else {
            progressMetaScore.style.width = '0%';
            valMetaScore.innerText = 'N/A';
        }

        // Render triggers
        triggersList.innerHTML = '';
        if (data.triggers && data.triggers.length > 0) {
            data.triggers.forEach(trig => {
                const li = document.createElement('li');
                li.innerHTML = `
                    <span class="trigger-badge">${trig.type}</span>
                    <span class="trigger-desc">${trig.description}</span>
                    <span class="trigger-weight">+${trig.weight ? (trig.weight * 100).toFixed(0) : '0'}%</span>
                `;
                triggersList.appendChild(li);
            });
        } else {
            triggersList.innerHTML = '<li class="no-triggers">No specific security threat patterns identified.</li>';
        }

        // Render OCR Section
        if (data.details.image && data.details.image.ocr_text) {
            ocrResultsSection.classList.remove('hidden');
            valOcrText.innerText = data.details.image.ocr_text;
        } else {
            ocrResultsSection.classList.add('hidden');
        }

        // Render Redirect Timeline Section
        if (data.details.url && data.details.url.chain && data.details.url.chain.length > 1) {
            redirectResultsSection.classList.remove('hidden');
            valRedirectChain.innerHTML = '';
            data.details.url.chain.forEach((hop, idx) => {
                const step = document.createElement('div');
                step.className = `timeline-step ${hop.is_suspicious ? 'suspicious' : ''}`;
                step.innerHTML = `
                    <span class="step-domain">Hop #${idx + 1}: ${hop.domain || 'Unknown Redirect'} ${hop.is_suspicious ? '<span class="text-red">(Malicious TLD/Pattern)</span>' : ''}</span>
                    <span class="step-url">${hop.url}</span>
                `;
                valRedirectChain.appendChild(step);
            });
        } else {
            redirectResultsSection.classList.add('hidden');
        }

        // Smooth scroll to results on mobile devices
        if (window.innerWidth < 1100) {
            document.getElementById('results-container').scrollIntoView({ behavior: 'smooth' });
        }
    }

    function setProgressColor(element, score) {
        if (score >= 0.75) {
            element.style.background = 'var(--red-color)';
        } else if (score >= 0.45) {
            element.style.background = 'orange';
        } else {
            element.style.background = 'var(--green-color)';
        }
    }

    async function loadStats() {
        try {
            const response = await fetch('/api/stats');
            if (!response.ok) return;
            const stats = await response.json();

            // Set System OCR Header name
            document.getElementById('ocr-engine-name').innerText = stats.system.ocr_engine;

            // Counters
            animateCounter(document.getElementById('val-scanned'), stats.session.processed_count);
            animateCounter(document.getElementById('val-spam'), stats.session.spam_count);
            animateCounter(document.getElementById('val-ham'), stats.session.ham_count);

            // Ratio calculation
            const ratio = stats.session.processed_count > 0
                ? (stats.session.spam_count / stats.session.processed_count) * 100
                : 0.0;
            document.getElementById('val-ratio').innerText = `${ratio.toFixed(1)}%`;

        } catch (err) {
            console.error("Failed to load statistics: ", err);
        }
    }

    function animateCounter(element, targetValue) {
        const currentValue = parseInt(element.innerText) || 0;
        if (currentValue === targetValue) return;

        const duration = 800; // ms
        const steps = 30;
        const stepTime = duration / steps;
        const diff = targetValue - currentValue;
        let step = 0;

        const timer = setInterval(() => {
            step++;
            const val = Math.round(currentValue + (diff * (step / steps)));
            element.innerText = val;
            if (step >= steps) {
                clearInterval(timer);
                element.innerText = targetValue;
            }
        }, stepTime);
    }

    function showToast(message, type = "info") {
        const toast = document.getElementById('app-toast');
        const icon = document.getElementById('toast-icon');
        const msg = document.getElementById('toast-msg');

        msg.innerText = message;

        // Reset classes
        icon.className = "fa-solid toast-icon";
        toast.className = "toast";

        if (type === "success") {
            icon.classList.add('fa-circle-check', 'text-green');
            toast.style.borderColor = "var(--green-color)";
        } else if (type === "error") {
            icon.classList.add('fa-circle-exclamation', 'text-red');
            toast.style.borderColor = "var(--red-color)";
        } else {
            icon.classList.add('fa-circle-info', 'text-blue');
            toast.style.borderColor = "var(--blue-color)";
        }

        toast.classList.remove('hidden');

        // Hide after 3.5s
        setTimeout(() => {
            toast.classList.add('hidden');
        }, 3500);
    }

    async function simulateFeedItem() {
        // Pick a random sample from simulator seed list
        const randIndex = Math.floor(Math.random() * simulatorSamples.length);
        const sample = simulatorSamples[randIndex];

        try {
            // Build fetch query
            const payload = {
                channel: sample.channel,
                text: sample.text
            };

            // Injected links simulation inside text
            if (sample.isSpam) {
                const urls = sample.text.match(/https?:\/\/[^\s]+/g);
                if (urls && urls.length > 0) {
                    payload.url = urls[0];
                }
            }

            const response = await fetch('/api/classify', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            if (!response.ok) return;
            const res = await response.json();

            // Create feed DOM node
            feedEmpty.classList.add('hidden');
            const feedItem = document.createElement('div');
            feedItem.className = `feed-item ${res.is_spam ? 'spam' : ''}`;
            feedItem.innerHTML = `
                <div class="feed-item-header">
                    <span>${sample.channel}</span>
                    <span class="feed-item-score ${res.is_spam ? 'text-red' : 'text-green'}">Score: ${(res.score * 100).toFixed(0)}%</span>
                </div>
                <div class="feed-item-text">${sample.text}</div>
            `;

            // Insert at the top of the feed list
            streamFeedList.insertBefore(feedItem, streamFeedList.firstChild);

            // Keep only latest 6 items
            if (streamFeedList.children.length > 7) {
                streamFeedList.removeChild(streamFeedList.lastChild);
            }

            // Animate bins count
            const hamCountVal = parseInt(binHamCount.innerText) || 0;
            const spamCountVal = parseInt(binSpamCount.innerText) || 0;
            if (res.is_spam) {
                binSpamCount.innerText = spamCountVal + 1;
                // Add mini red glow flash
                binSpamCount.parentElement.classList.add('animate-pulse');
                setTimeout(() => binSpamCount.parentElement.classList.remove('animate-pulse'), 500);
            } else {
                binHamCount.innerText = hamCountVal + 1;
                // Add mini green glow flash
                binHamCount.parentElement.classList.add('animate-pulse');
                setTimeout(() => binHamCount.parentElement.classList.remove('animate-pulse'), 500);
            }

        } catch (err) {
            console.error("Simulation failed:", err);
        }
    }

    /* --- Authentication & Session Registry Logic --- */

    let googleProfileRetrieved = false;
    let retrievedEmail = '';
    let retrievedName = '';
    let retrievedAvatar = '';

    // User registry in localStorage
    function getUsersRegistry() {
        let users = localStorage.getItem('aegis_users');
        if (!users) {
            users = JSON.stringify({});
            localStorage.setItem('aegis_users', users);
        }
        try {
            return JSON.parse(users);
        } catch (e) {
            return {};
        }
    }

    function registerUser(name, email, password) {
        const users = getUsersRegistry();
        if (users[email.toLowerCase()]) {
            return false;
        }
        users[email.toLowerCase()] = {
            name: name,
            password: password,
            role: 'Operator',
            org: '',
            country: '',
            picture: ''
        };
        localStorage.setItem('aegis_users', JSON.stringify(users));
        return true;
    }

    function validateUserCredentials(email, password) {
        const users = getUsersRegistry();
        const user = users[email.toLowerCase()];
        if (user && user.password === password) {
            return {
                name: user.name,
                email: email.toLowerCase(),
                role: user.role,
                org: user.org || '',
                country: user.country || '',
                picture: user.picture || ''
            };
        }
        return null;
    }

    // Alert Handling
    function showLoginAlert(message) {
        if (loginAuthAlert && loginAuthAlertMessage) {
            loginAuthAlertMessage.innerText = message;
            loginAuthAlert.classList.remove('hidden');
        }
    }

    function hideLoginAlert() {
        if (loginAuthAlert) loginAuthAlert.classList.add('hidden');
    }

    function showSignupAlert(message) {
        if (signupAuthAlert && signupAuthAlertMessage) {
            signupAuthAlertMessage.innerText = message;
            signupAuthAlert.classList.remove('hidden');
        }
    }

    function hideSignupAlert() {
        if (signupAuthAlert) signupAuthAlert.classList.add('hidden');
    }

    // Routing Logic (SPA Router)
    function handleRouteChange() {
        const hash = window.location.hash || '#/';
        hideLoginAlert();
        hideSignupAlert();

        // Check auth requirements
        const sessionActive = localStorage.getItem('aegis_session') !== null;

        // Hide all pages initially
        if (landingPage) landingPage.classList.add('hidden');
        if (loginPage) loginPage.classList.add('hidden');
        if (signupPage) signupPage.classList.add('hidden');
        if (appContainer) appContainer.classList.add('hidden');

        // Manage public header visibility
        if (hash === '#/dashboard') {
            if (publicNav) publicNav.classList.add('hidden');
        } else {
            if (publicNav) publicNav.classList.remove('hidden');
            updateNavActiveIndicator(hash);
        }

        // Route routing table
        if (hash === '#/' || hash.startsWith('#/features') || hash.startsWith('#/how-it-works') || hash.startsWith('#/about') || hash.startsWith('#/contact')) {
            if (landingPage) landingPage.classList.remove('hidden');
            
            // Handle scrolling for sub-sections
            if (hash.startsWith('#/features')) {
                const el = document.getElementById('features-section');
                if (el) el.scrollIntoView({ behavior: 'smooth' });
            } else if (hash.startsWith('#/how-it-works')) {
                const el = document.getElementById('how-it-works-section');
                if (el) el.scrollIntoView({ behavior: 'smooth' });
            } else if (hash.startsWith('#/about')) {
                const el = document.getElementById('about-section');
                if (el) el.scrollIntoView({ behavior: 'smooth' });
            } else if (hash.startsWith('#/contact')) {
                const el = document.getElementById('contact-section');
                if (el) el.scrollIntoView({ behavior: 'smooth' });
            } else {
                window.scrollTo({ top: 0, behavior: 'smooth' });
            }
        } else if (hash === '#/login') {
            if (sessionActive) {
                window.location.hash = '#/dashboard';
            } else {
                if (loginPage) loginPage.classList.remove('hidden');
            }
        } else if (hash === '#/signup') {
            if (sessionActive) {
                window.location.hash = '#/dashboard';
            } else {
                if (signupPage) signupPage.classList.remove('hidden');
            }
        } else if (hash === '#/dashboard') {
            if (!sessionActive) {
                window.location.hash = '#/login';
                showToast("Please sign in to access the dashboard", "error");
            } else {
                if (appContainer) appContainer.classList.remove('hidden');
                
                // Initialize user profile header details
                const userData = JSON.parse(localStorage.getItem('aegis_session'));
                if (userNameEl) userNameEl.innerText = userData.name;
                if (userEmailEl) userEmailEl.innerText = userData.email;
                if (userData.picture && userAvatarImg) {
                    userAvatarImg.src = userData.picture;
                    userAvatarImg.classList.remove('hidden');
                    if (userAvatarFallback) userAvatarFallback.classList.add('hidden');
                } else if (userAvatarFallback) {
                    const initials = userData.name.split(' ').map(n => n[0]).join('').substring(0, 2).toUpperCase();
                    userAvatarFallback.innerText = initials;
                    if (userAvatarImg) userAvatarImg.classList.add('hidden');
                    userAvatarFallback.classList.remove('hidden');
                }
                if (userProfileWidget) userProfileWidget.classList.remove('hidden');
                loadStats();
            }
        } else {
            // Default fallback
            window.location.hash = '#/';
        }
    }

    function updateNavActiveIndicator(hash) {
        const links = document.querySelectorAll('.public-nav .nav-link');
        links.forEach(link => {
            const href = link.getAttribute('href');
            if (hash.startsWith(href)) {
                link.classList.add('active');
            } else if (hash === '#/' && href === '#/') {
                link.classList.add('active');
            } else {
                link.classList.remove('active');
            }
        });
    }

    window.addEventListener('hashchange', handleRouteChange);

    // Splash screen loading sequence
    function runSplashSequence() {
        const statuses = [
            { text: "Configuring Heuristics core...", time: 300, progress: 20 },
            { text: "Connecting to Bayes vocabularies...", time: 600, progress: 45 },
            { text: "Loading system OCR engines...", time: 900, progress: 70 },
            { text: "Decoupling threat vectors...", time: 1200, progress: 90 },
            { text: "Ready!", time: 1500, progress: 100 }
        ];

        statuses.forEach(status => {
            setTimeout(() => {
                if (splashStatus) splashStatus.innerText = status.text;
                if (splashProgress) splashProgress.style.width = `${status.progress}%`;

                if (status.progress === 100) {
                    setTimeout(() => {
                        if (splashScreen) splashScreen.classList.add('fade-out');
                        handleRouteChange();
                    }, 400);
                }
            }, status.time);
        });
    }

    function authenticateUser(userData) {
        userSession = userData;
        localStorage.setItem('aegis_session', JSON.stringify(userData));
        window.location.hash = '#/dashboard';
        showToast(`Welcome back, ${userData.name}!`, "success");
    }

    // Google Identity Services (GIS) Callback
    function parseJwt(token) {
        try {
            var base64Url = token.split('.')[1];
            var base64 = base64Url.replace(/-/g, '+').replace(/_/g, '/');
            var jsonPayload = decodeURIComponent(window.atob(base64).split('').map(function (c) {
                return '%' + ('00' + c.charCodeAt(0).toString(16)).slice(-2);
            }).join(''));
            return JSON.parse(jsonPayload);
        } catch (err) {
            console.error("JWT decoding failed", err);
            return null;
        }
    }

    let tokenClient = null;

    // Fetch configuration from the backend
    async function loadGoogleConfig() {
        try {
            const res = await fetch('/api/config');
            if (res.ok) {
                const data = await res.json();
                const backendClientId = data.google_client_id || '';
                
                // If backend provides a client ID and it's not a placeholder, prioritize it
                if (backendClientId && 
                    !backendClientId.includes('your-google-client-id-here') && 
                    !backendClientId.includes('placeholder')) {
                    googleClientId = backendClientId;
                    localStorage.setItem('aegis_google_client_id', googleClientId);
                    if (googleClientIdInput) {
                        googleClientIdInput.value = googleClientId;
                    }
                }
            }
        } catch (err) {
            console.error("Failed to load Google client ID from backend:", err);
        }
        
        // Update banners based on loaded configuration
        updateGoogleWarningBanners();
    }

    function updateGoogleWarningBanners() {
        const loginSection = document.getElementById('login-google-section');
        const loginDivider = document.getElementById('login-google-divider');
        const signupSection = document.getElementById('signup-google-section');
        const signupDivider = document.getElementById('signup-google-divider');

        const isConfigured = googleClientId &&
                             !googleClientId.includes('your-google-client-id-here') &&
                             !googleClientId.includes('placeholder');

        if (isConfigured) {
            // Show Google sign-in buttons and dividers
            if (loginSection) loginSection.classList.remove('hidden');
            if (loginDivider) loginDivider.classList.remove('hidden');
            if (signupSection) signupSection.classList.remove('hidden');
            if (signupDivider) signupDivider.classList.remove('hidden');
            initGoogleGIS();
        } else {
            // Hide Google sign-in entirely — clean email/password only
            if (loginSection) loginSection.classList.add('hidden');
            if (loginDivider) loginDivider.classList.add('hidden');
            if (signupSection) signupSection.classList.add('hidden');
            if (signupDivider) signupDivider.classList.add('hidden');
        }
    }

    function signInWithGoogle() {
        const isConfigured = googleClientId &&
                             !googleClientId.includes('your-google-client-id-here') &&
                             !googleClientId.includes('placeholder');

        if (!isConfigured) {
            showToast("Google Sign-In is not configured. Please use email/password instead.", "error");
            return;
        }

        // Validate Client ID format
        const clientIdRegex = /^[0-9]+-[a-zA-Z0-9_.-]+\.apps\.googleusercontent\.com$/;
        if (!clientIdRegex.test(googleClientId)) {
            showToast("Invalid Client ID format.", "error");
            return;
        }

        if (window.google && window.google.accounts && window.google.accounts.oauth2) {
            try {
                if (!tokenClient) {
                    tokenClient = window.google.accounts.oauth2.initTokenClient({
                        client_id: googleClientId,
                        scope: 'openid profile email',
                        callback: async (tokenResponse) => {
                            if (tokenResponse && tokenResponse.error) {
                                console.error("Google OAuth response error:", tokenResponse.error);
                                if (tokenResponse.error === 'access_denied') {
                                    showToast("Login Cancelled: User declined to authenticate.", "warning");
                                } else if (tokenResponse.error === 'popup_blocked') {
                                    showToast("Login Failed: Popup blocked by browser. Please enable popups.", "error");
                                } else if (tokenResponse.error === 'invalid_client' || tokenResponse.error === 'origin_mismatch') {
                                    // Show inline warning and guide user to email login
                                    const warningSignin = document.getElementById('login-google-warning');
                                    if (warningSignin) warningSignin.classList.remove('hidden');
                                    showToast("Google Sign-In blocked: origin not registered. Use email login below.", "error");
                                } else {
                                    showToast(`Google Sign-In failed: ${tokenResponse.error_description || tokenResponse.error}`, "error");
                                }
                                return;
                            }

                            if (tokenResponse && tokenResponse.access_token) {
                                showToast("Google Account authenticated! Retrieving profile...", "info");
                                try {
                                    const res = await fetch(`https://www.googleapis.com/oauth2/v3/userinfo?access_token=${tokenResponse.access_token}`);
                                    if (!res.ok) throw new Error("UserInfo fetch failed");
                                    const profile = await res.json();
                                    handleGoogleProfileRetrieved(profile.name, profile.email, profile.picture);
                                } catch (err) {
                                    console.error(err);
                                    showToast("Failed to retrieve Google profile data", "error");
                                }
                            } else {
                                showToast("Authentication failed: No access token returned", "error");
                            }
                        },
                        error_callback: (err) => {
                            console.error("GIS Token Client error callback:", err);
                            // If origin error, show inline warning instead of navigating away
                            if (err && (err.type === 'popup_failed_to_open' || err.message?.includes('origin'))) {
                                const warningSignin = document.getElementById('login-google-warning');
                                if (warningSignin) warningSignin.classList.remove('hidden');
                                showToast("Google Sign-In blocked. Use email/password login below.", "error");
                            } else {
                                showToast(`Google Sign-In failed: ${err.message || 'OAuth error'}`, "error");
                            }
                        }
                    });
                }
                tokenClient.requestAccessToken({ prompt: 'select_account' });
            } catch (err) {
                console.error("Failed to initialize Google token client:", err);
                showToast(`Failed to initialize Google login: ${err.message}`, "error");
            }
        } else {
            showToast("Google Identity Services script is loading. Please wait a moment.", "info");
        }
    }

    function handleGoogleProfileRetrieved(name, email, picture = '') {
        const users = getUsersRegistry();
        const emailLower = email.toLowerCase();
        let existingUser = users[emailLower];

        if (!existingUser) {
            // User doesn't exist, register them immediately on the spot!
            existingUser = {
                name: name,
                password: 'google_oauth_bypass',
                role: 'Operator',
                org: '',
                country: '',
                picture: picture || ''
            };
            users[emailLower] = existingUser;
            localStorage.setItem('aegis_users', JSON.stringify(users));
            showToast("Google Account Registered! Welcome onboard.", "success");
        }

        // Sign in operator
        authenticateUser({
            name: existingUser.name,
            email: emailLower,
            role: existingUser.role || "Operator",
            picture: picture || existingUser.picture || ""
        });
    }

    function initGoogleGIS() {
        tokenClient = null;
    }

    if (btnGoogleLoginSignin) {
        btnGoogleLoginSignin.addEventListener('click', () => {
            signInWithGoogle();
        });
    }

    if (btnGoogleLoginSignup) {
        btnGoogleLoginSignup.addEventListener('click', () => {
            signInWithGoogle();
        });
    }

    // Public Landing Page Contact Form Submit
    const landingContactForm = document.getElementById('landing-contact-form');
    if (landingContactForm) {
        landingContactForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const btnSubmit = document.getElementById('btn-submit-contact');
            const originalContent = btnSubmit.innerHTML;
            btnSubmit.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Encrypting & Sending...';
            btnSubmit.disabled = true;

            setTimeout(() => {
                btnSubmit.innerHTML = originalContent;
                btnSubmit.disabled = false;
                landingContactForm.reset();
                showToast("Transmission successfully dispatched to Aegis Core operators.", "success");
            }, 1000);
        });
    }

    // Login Form Submit Listener
    if (credentialsLoginForm) {
        credentialsLoginForm.addEventListener('submit', (e) => {
            e.preventDefault();
            hideLoginAlert();

            const email = loginEmailInput.value.trim();
            const password = loginPasswordInput.value;

            if (!email || !password) {
                showLoginAlert("Please enter your email and password.");
                return;
            }

            const validatedUser = validateUserCredentials(email, password);
            if (validatedUser) {
                const btnSubmit = document.getElementById('btn-submit-login');
                const originalContent = btnSubmit.innerHTML;
                btnSubmit.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Unlocking Gateway...';
                btnSubmit.disabled = true;

                setTimeout(() => {
                    btnSubmit.innerHTML = originalContent;
                    btnSubmit.disabled = false;
                    credentialsLoginForm.reset();
                    authenticateUser({
                        name: validatedUser.name,
                        email: validatedUser.email,
                        role: validatedUser.role,
                        picture: validatedUser.picture || ""
                    });
                }, 800);
            } else {
                showLoginAlert("No account found with these credentials. Please sign up first, or check your password.");
                showToast("Authentication failed", "error");
            }
        });
    }

    // Demo Login Button
    const btnDemoLogin = document.getElementById('btn-demo-login');
    if (btnDemoLogin) {
        btnDemoLogin.addEventListener('click', () => {
            // Register demo user if not exists
            const demoEmail = 'demo@aegisshield.ai';
            const demoPassword = 'demo123';
            const demoName = 'Demo Operator';
            const users = getUsersRegistry();
            if (!users[demoEmail]) {
                registerUser(demoName, demoEmail, demoPassword);
            }
            // Auto-fill form and log in
            if (loginEmailInput) loginEmailInput.value = demoEmail;
            if (loginPasswordInput) loginPasswordInput.value = demoPassword;
            const demoUser = validateUserCredentials(demoEmail, demoPassword);
            if (demoUser) {
                authenticateUser({ name: demoUser.name, email: demoUser.email, role: demoUser.role, picture: '' });
                showToast('Logged in as Demo Operator!', 'success');
            }
        });
    }
    // Sign-Up Form Submit Listener (Simple)
    if (credentialsSignupForm) {
        credentialsSignupForm.addEventListener('submit', (e) => {
            e.preventDefault();
            hideSignupAlert();

            const name = signupNameInput.value.trim();
            const email = signupEmailInput.value.trim();
            const password = signupPasswordInput.value;

            if (password.length < 6) {
                showSignupAlert("Passkey must be at least 6 characters.");
                return;
            }

            const success = registerUser(name, email, password);
            if (success) {
                const btnSubmit = document.getElementById('btn-submit-signup');
                const originalContent = btnSubmit.innerHTML;
                btnSubmit.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> Initializing operator...';
                btnSubmit.disabled = true;

                setTimeout(() => {
                    btnSubmit.innerHTML = originalContent;
                    btnSubmit.disabled = false;
                    credentialsSignupForm.reset();

                    if (loginEmailInput) {
                        loginEmailInput.value = email;
                    }

                    window.location.hash = '#/login';
                    showToast("Registration successful! Please login with your credentials.", "success");
                }, 800);
            } else {
                showSignupAlert("This email is already registered.");
                showToast("Registration failed", "error");
            }
        });
    }

    // Configuration ID settings listeners
    if (btnToggleConfig) {
        btnToggleConfig.addEventListener('click', () => {
            if (googleConfigPanel) googleConfigPanel.classList.toggle('hidden');
        });
    }

    if (btnApplyClientId) {
        btnApplyClientId.addEventListener('click', () => {
            const id = googleClientIdInput.value.trim();
            if (!id) {
                showToast("Please enter a valid Google Client ID", "error");
                return;
            }
            googleClientId = id;
            localStorage.setItem('aegis_google_client_id', id);
            initGoogleGIS();
            showToast("Google Client ID applied. Real Google Sign-In active!", "success");
            if (googleConfigPanel) googleConfigPanel.classList.add('hidden');
        });
    }

    if (btnResetClientId) {
        btnResetClientId.addEventListener('click', () => {
            googleClientId = '';
            googleClientIdInput.value = '';
            localStorage.removeItem('aegis_google_client_id');
            tokenClient = null;
            showToast("Google Client ID configurations reset.", "info");
            if (googleConfigPanel) googleConfigPanel.classList.add('hidden');
        });
    }

    // Sign Out Action
    if (btnSignout) {
        btnSignout.addEventListener('click', () => {
            if (splashStatus && splashProgress && splashScreen) {
                splashStatus.innerText = "Terminating secure console session...";
                splashProgress.style.width = "0%";
                splashScreen.classList.remove('fade-out');
            }

            let progress = 0;
            const interval = setInterval(() => {
                progress += 30;
                if (splashProgress) splashProgress.style.width = `${progress}%`;
                if (progress >= 100) {
                    clearInterval(interval);
                    setTimeout(() => {
                        localStorage.removeItem('aegis_session');
                        userSession = null;

                        if (userProfileWidget) userProfileWidget.classList.add('hidden');
                        if (appContainer) appContainer.classList.add('hidden');
                        if (credentialsLoginForm) credentialsLoginForm.reset();
                        
                        window.location.hash = '#/login';
                        if (splashScreen) splashScreen.classList.add('fade-out');
                        showToast("Session disconnected. Locked console.", "info");
                    }, 200);
                }
            }, 80);
        });
    }

    // Auto initialize users registry
    getUsersRegistry();

    // Initialize GIS Client ID from storage (fallback local copy)
    if (googleClientId && googleClientIdInput) {
        googleClientIdInput.value = googleClientId;
    }

    // Load remote configurations from the backend on page load
    loadGoogleConfig();

    // Initialize Splash sequence on page load
    runSplashSequence();
});
