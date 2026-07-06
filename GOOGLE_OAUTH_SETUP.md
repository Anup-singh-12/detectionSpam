# Google OAuth 2.0 Integration Setup Guide

Follow these steps to generate a valid Google OAuth Client ID and configure it in the Aegis Spam Shield application.

## Step 1: Create a Google Cloud Project
1. Open the [Google Cloud Console](https://console.cloud.google.com/).
2. Click the project dropdown in the top-left header bar and select **New Project**.
3. Name your project (e.g., `Aegis Spam Shield`) and click **Create**.

## Step 2: Configure the OAuth Consent Screen
1. Go to the navigation menu, search for, and select **APIs & Services** > **OAuth consent screen**.
2. Select **External** User Type (or **Internal** if using a Google Workspace organization) and click **Create**.
3. Fill in the required App Information:
   - **App name:** `Aegis Spam Shield`
   - **User support email:** (Your Google email address)
   - **Developer contact information:** (Your Google email address)
4. Click **Save and Continue** through the scopes and test users sections, then click **Back to Dashboard**.

## Step 3: Create OAuth 2.0 Credentials
1. Select **Credentials** in the left-hand navigation pane.
2. Click **+ CREATE CREDENTIALS** at the top and select **OAuth client ID**.
3. Set the **Application type** to **Web application**.
4. Set the **Name** to `Aegis Spam Shield Local Host Client`.
5. Under **Authorized JavaScript origins**, click **+ ADD URI** and add:
   - `http://localhost:5000`
   - `http://127.0.0.1:5000`
6. Under **Authorized redirect URIs**, click **+ ADD URI** and add:
   - `http://localhost:5000`
   - `http://127.0.0.1:5000`
7. Click **Create**. Copy the generated **Client ID** from the confirmation dialog.

## Step 4: Configure Environment Variables
1. In the root directory of your project (`d:\spamdetection`), create a file named `.env`.
2. Copy your Client ID and insert it into the file:
   ```env
   GOOGLE_CLIENT_ID=your-copied-client-id.apps.googleusercontent.com
   ```
3. Restart the Flask server. The application will detect the environment variable on startup and activate Google authentication.
