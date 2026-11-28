// An e-mail draft in the expert's own mail program. The app has no mail service and no addresses of Suva's teams.

/** A `mailto:` link without a recipient: the expert chooses the addresses in the mail program. */
export function mailtoOf(subject: string, body: string): string {
  return `mailto:?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
}
