"""Synthetic approved IT runbooks and labelled training examples."""
RUNBOOKS = [
("KB-001","VPN connection failure","vpn|tunnel|809|gateway",["Check internet connectivity and confirm you are using the approved VPN client.","Reconnect to the approved VPN gateway once.","If error 809 persists, record the error and contact network support."]),
("KB-002","Password reset","password|forgot|locked|reset",["Use the official self-service password reset portal.","Contact identity support if you cannot verify your identity."]),
("KB-003","MFA recovery","mfa|authenticator|otp|verification code",["Use the official identity recovery process.","Contact identity support for verified MFA recovery."]),
("KB-004","Outlook mail delivery","outlook|outbox|mail delivery|email not sending",["Check network connectivity and the Outbox.","Restart Outlook and contact messaging support if the problem continues."]),
("KB-005","Printer offline","printer|printing|print queue",["Check printer power, paper and network connectivity.","Select the approved printer and retry a test page."]),
("KB-006","Slow computer","slow computer|slow laptop|performance|high cpu",["Save your work and inspect resource usage in Task Manager.","Restart during an approved window and contact desktop support if needed."]),
("KB-007","Application permissions","access denied|permission|unauthorized access",["Confirm the application name and approved account.","Submit an access request through the official service desk."]),
("KB-008","Wi-Fi or DNS","wi-fi|wifi|dns|wireless",["Verify the approved network and reconnect once.","Test another approved internal site and escalate repeated failures."]),
("KB-009","Low disk space","disk space|storage full|disk full",["Review storage usage through approved operating system tools.","Request desktop support before removing business or system files."]),
("KB-010","Teams audio and video","teams|microphone|camera|video meeting",["Confirm the selected audio or video device in Teams settings.","Close competing conferencing applications and test again."]),
("KB-011","Software installation","install|installer|installation|software catalog",["Request software through the approved software catalog.","Capture the installation error and contact desktop support."]),
("KB-012","Service outage","outage|downtime|service down|unavailable",["Capture affected service, start time and business impact.","Check the official service status page and contact operations."]),
("KB-013","Phishing and malware","phishing|malware|ransomware|suspicious attachment",["Stop interacting with the suspicious content.","Report the incident to the security team through the approved channel."]),
("KB-014","External monitor","monitor blank|external display|display cable",["Check display power and approved cable connections.","Confirm the display selection in operating system settings."]),
("KB-015","Keyboard issue","keyboard|key not working",["Check approved keyboard connections and input settings.","Contact desktop support if the problem continues."]),
("KB-016","Browser certificate error","certificate error|ssl error|tls error",["Check device date and time settings.","Report the certificate error to support without bypassing browser warnings."]),
]
TRAIN = {
"Network":["vpn error 809","vpn tunnel failure","wifi disconnecting","dns lookup failed","network gateway timeout","wireless network unavailable","internet connection drops","cannot connect vpn","network latency","vpn client not connecting"],
"Identity":["forgot password","account locked","mfa code missing","authenticator lost","login failed","reset password","access denied","permissions missing","verification code expired","identity authentication issue"],
"Software":["outlook mail stuck","teams camera issue","application crashes","installation failed","excel freezes","email delivery problem","browser certificate error","software not responding","microphone teams","application error"],
"Hardware":["printer offline","disk space low","slow computer","laptop overheating","monitor blank","keyboard not working","storage full","display cable problem","hardware failure","printer paper jam"],
"Security":["phishing email","malware detection","ransomware attack","suspicious attachment","credential theft","unexpected mfa prompt","security breach","stolen password","malicious link","compromised account"],
"Operations":["service outage","production downtime","multiple users affected","server outage","application unavailable everyone","major incident","service down","system unavailable offices","service disruption","widespread outage"]
}
