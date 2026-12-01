"""One-time: get a Dropbox refresh token for DROPBOX_REFRESH_TOKEN (needs DROPBOX_APP_KEY and DROPBOX_APP_SECRET)."""
from dropbox import DropboxOAuth2FlowNoRedirect

from integrations.settings import env


def main():
    flow = DropboxOAuth2FlowNoRedirect(env("DROPBOX_APP_KEY"), env("DROPBOX_APP_SECRET"), token_access_type="offline")
    print("1. Open:", flow.start())
    print("2. Click Allow, copy the code.")
    result = flow.finish(input("3. Paste the code here: ").strip())
    print("DROPBOX_REFRESH_TOKEN=" + result.refresh_token)


if __name__ == "__main__":
    main()
