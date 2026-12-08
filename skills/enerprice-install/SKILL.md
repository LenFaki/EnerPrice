---
name: enerprice-install
description: Help install, update and initially configure EnerPrice in Home Assistant through HACS. Use for missing EnerPrice price sensors after download, first supplier/market setup or installation troubleshooting. Provide documentation-based guidance without Home Assistant access.
---

# EnerPrice installation

Answer in the user's language. Read [installation reference](references/installation.md) before giving steps.

1. Establish whether the user is installing, updating or troubleshooting. Use already supplied details; ask only for a missing installed version, market (NL/BE) or the step that failed when it changes the answer.
2. Use the documentation for that installed release. Read the referenced official repository files when browsing is available. Separate released behavior from main-branch proposals. If sources cannot be reached, state the bundled v2.7.6 baseline and avoid claims about the newest release or current supplier amounts.
3. Guide the user through the HACS download, restart and **Add integration** steps. Explain that downloading the integration and configuring it are separate operations. Never equate a HACS update entity with working price sensors.
4. Configure the market and supplier deliberately. For own-contract choices, use customer-confirmed contract fees, VAT basis and settlement interval. Explain NL estimates versus BE wholesale-only prices; do not apply NL all-in instructions to BE.
5. Verify the actual EnerPrice entities on the user's integration page. Give the shortest next step that resolves the observed blocker. Ask for the exact error text if needed, excluding credentials.

Keep ordinary price setup usable without P1, solar, gas or Forecast.Solar. Explain advanced advice only when requested. Preserve existing settings/entity IDs during updates; do not recommend removing a working integration as a routine update step.

Provide instructions and reviewable examples only. Do not request tokens, credentials or HA access, claim to have installed anything, perform live actions, or switch devices. A skill does not install EnerPrice or activate a supplier contract. Link the specific documentation used and state what remains for the user to do.
