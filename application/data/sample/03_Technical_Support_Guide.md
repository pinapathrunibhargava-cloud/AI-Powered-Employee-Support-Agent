# Technical Support Troubleshooting Guide (Synthetic Internal Guide)

## 1. Company VPN Access Troubleshooting
If you cannot access the company VPN, follow these documented troubleshooting steps before escalating:

1. **Verify Active Internet & MFA Prompt**: Confirm your local network connection is active and approve any pending multi-factor authentication (MFA) push notification on your registered mobile device.
2. **Refresh SSO Session**: Open your SSO identity dashboard and confirm your corporate session has not expired.
3. **Switch VPN Gateway Profile**: If the primary gateway fails to connect, switch from `corp-vpn-primary` to the secondary `corp-vpn-backup` profile in your VPN client.
4. **Clear Stale DNS / Reconnect Client**: Disconnect completely, wait 10 seconds, flush local DNS cache (`ipconfig /flushdns` on Windows), and reconnect.
5. **Escalate Access Issues**: If authentication fails with `ERR_MFA_LOCKED` or certificate expiration, submit a support request with error screenshots and confirm your Onboarding & Access setup is active.

## 2. Password Lockouts
Corporate passwords lock for 15 minutes after 5 consecutive failed sign-in attempts. Wait for automatic unlock or contact HR & IT Operations with employee code verification.
