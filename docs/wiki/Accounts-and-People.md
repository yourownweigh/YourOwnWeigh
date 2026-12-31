> [!NOTE]
> Accounts, the import of old readings and OpenID Connect are new in v0.7.0. Up to v0.6.1 there is one login for everyone, with the username `admin`.

YOW knows two things that sound alike:

- **People** stand on the scale. They have a height, an age and readings.
- **Accounts** sign in to the web app.

One account can be linked to several people, say you and your kids. A person doesn't need an account at all.

## Roles

| | Administrator | User |
| --- | --- | --- |
| Sees | everyone | only the people linked to the account |
| Edits | everything: scales, firmware, accounts, backup | the profiles of those people |

Every household needs at least one administrator with a password.

## Add someone

1. Is the person in YOW yet? If not: **Users → Add User**.
2. Go to **Admin → Accounts → Add Account**, choose a username, a password and the role.
3. Under **People**, select who the account may see.

## Bring readings from Withings

1. At Withings, request your data with "Download my data". You get a ZIP file.
2. In YOW, open the person's readings and click **Import from Withings**.
3. Choose the ZIP and the time zone the readings were taken in, then click **Preview**.
4. Check the numbers and click **Import**.

Nothing is saved before the last step. Importing the same file again doesn't create duplicates.

> [!TIP]
> Leave **Also send to Apple Health** off if the Withings app already wrote these readings to Apple Health. Otherwise you get them twice.

## Sign in with Pocket ID, Authentik, Keycloak …

YOW supports OpenID Connect. Set it up under **Admin → OIDC Sign-In** and register the redirect URI shown there with your provider. Accounts without a password can create a **Sync API Token** on their **Account** page for apps and the Apple Health Shortcut.

[All OpenID Connect settings](https://github.com/yourownweigh/YourOwnWeigh/blob/main/server/README.md#openid-connect-sign-in)
