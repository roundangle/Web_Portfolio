# roundangle.tv DNS — before the GitHub Pages switch

Copied from GoDaddy DNS management on 2026-12-10, before any changes. Nameservers are
GoDaddy's (ns53/ns54.domaincontrol.com). At this point the website is on Squarespace and
email is on Google Workspace. To roll back the website, restore the 4 `A` records and the
`www` CNAME below.

The exact GoDaddy export (BIND zone file, 2026-12-10 18:27 UTC) is saved next to this file
as `dns-zone-2026-12-10.txt`. It matches the table below record for record.

| Type  | Name | Data | TTL |
|-------|------|------|-----|
| A     | @ | 198.185.159.144 | 1/2 Hour |
| A     | @ | 198.185.159.145 | 1/2 Hour |
| A     | @ | 198.49.23.144 | 1/2 Hour |
| A     | @ | 198.49.23.145 | 1/2 Hour |
| NS    | @ | ns53.domaincontrol.com. | 1 Hour |
| NS    | @ | ns54.domaincontrol.com. | 1 Hour |
| CNAME | calendar | calendar.secureserver.net. | 1 Hour |
| CNAME | email | email.secureserver.net. | 1 Hour |
| CNAME | fax | fax.secureserver.net. | 1 Hour |
| CNAME | files | files.secureserver.net. | 1 Hour |
| CNAME | ftp | roundangle.tv. | 1 Hour |
| CNAME | imap | imap.secureserver.net. | 1 Hour |
| CNAME | mail | pop.secureserver.net. | 1 Hour |
| CNAME | mobilemail | mobilemail-v01.prod.mesa1.secureserver.net. | 1 Hour |
| CNAME | ouz42o6626mk | gv-kk5oituc4yk324.dv.googlehosted.com. | 1 Hour |
| CNAME | ozh9if2lppni9coehfl4 | verify.squarespace.com. | 36000 seconds |
| CNAME | pay | paylinks.commerce.godaddy.com. | 1 Hour |
| CNAME | pop | pop.secureserver.net. | 1 Hour |
| CNAME | smtp | smtp.secureserver.net. | 1 Hour |
| CNAME | www | ext-cust.squarespace.com. | 1/2 Hour |
| CNAME | _domainconnect | _domainconnect.gd.domaincontrol.com. | 1 Hour |
| SOA   | @ | Primary nameserver: ns53.domaincontrol.com. | 1 Hour |
| MX    | @ | aspmx.l.google.com. (Priority 1) | 1 Hour |
| MX    | @ | alt1.aspmx.l.google.com. (Priority 5) | 1 Hour |
| MX    | @ | alt2.aspmx.l.google.com. (Priority 5) | 1 Hour |
| MX    | @ | alt3.aspmx.l.google.com. (Priority 10) | 1 Hour |
| MX    | @ | alt4.aspmx.l.google.com. (Priority 10) | 1 Hour |
| TXT   | @ | google-site-verification=qKVzBipjJh3Kd-1W_XmBnubjNafiJkJZeopwihqdLZg | 1 Hour |
| TXT   | @ | NETORGFT10924773.onmicrosoft.com | 1 Hour |
| TXT   | @ | v=spf1 include:dc-aa8e722993._spfm.roundangle.tv ~all | 1 Hour |
| TXT   | dc-aa8e722993._spfm | v=spf1 include:_spf.google.com ~all | 1 Hour |

## Planned change for GitHub Pages

Only the website records change; everything else stays.

| Action | Type | Name | Data |
|--------|------|------|------|
| Replace the 4 Squarespace A records with | A | @ | 185.199.108.153 · 185.199.109.153 · 185.199.110.153 · 185.199.111.153 |
| Edit | CNAME | www | roundangle.github.io |
| Add (when verifying the domain on GitHub) | TXT | (name GitHub gives you) | (value GitHub gives you) |
| Remove later, after cancelling Squarespace | CNAME | ozh9if2lppni9coehfl4 | verify.squarespace.com. |
