# Safety and Data-Handling Policy

## Prohibited repository content

Do not commit:

- Live or executable ransomware samples
- Malware binaries or payloads
- Credentials, access tokens, or private keys
- Personal files used as ransomware targets
- Restricted datasets without redistribution permission
- Raw paths or identifiers containing personal information

## Initial development

All initial implementation and automated tests must use harmless synthetic event records. Synthetic records may imitate event sequences statistically, but must not perform file encryption, deletion, persistence, privilege escalation, service disruption, or network propagation.

## Real-data requirements

Real malware-derived traces may be processed only when:

1. The data were lawfully obtained.
2. The licence permits the intended research use.
3. Executable malware is excluded from this repository.
4. Events are sanitised before sharing.
5. Any sample execution occurs in an authorised isolated environment.
6. Institutional or supervisor approval is obtained where required.

## Incident response

If prohibited or sensitive content is committed, stop development, revoke exposed credentials, remove the content from Git history, document the incident, and notify the project supervisor or repository owner.
