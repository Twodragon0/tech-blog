---
layout: post
title: "QR 코드 스캔 & Signal 보안 – 안전하게 이용하세요!"
date: 2025-02-22 11:49:58 +0900
last_modified_at: 2025-02-22T11:50:02+09:00
categories: [security]
tags: [QR-Code, Signal, Phishing, Messenger]
excerpt: "QR 코드는 정말 편리하지만, 스캔 전 반드시 주의해야 할 점들이 있어요. 안전하지 않은 QR 코드는 악성 웹사이트 접속, 악성 소프트웨어 설치, 피싱 공격 등 여러 위험을 내포하고 있답니다."
description: "QR 코드는 정말 편리하지만, 스캔 전 반드시 주의해야 할 점들이 있어요. 안전하지 않은 QR 코드는 악성 웹사이트 접속, 악성 소프트웨어 설치, 피싱 공격 등 여러 위험을 내포하고 있답니다."
keywords: [QR-Code, Signal, Phishing, Messenger]
author: Twodragon
comments: true
image: /assets/images/2025-02-22-QR_Code_Scan_And_Signal_Security.jpg
image_alt: "QR Code Scan and Signal Security"
toc: true
original_url: https://2twodragon.com/qr-code-scan-signal/
summary_card:
  title: "QR 코드 스캔 & Signal 보안 – 안전하게 이용하세요!"
  period: "2025-02-22"
  audience: "보안 분석가, 고위험군(군·외교·언론·임원) 보안 담당자, 일반 메신저 사용자"
  categories:
    - { class: "security", label: "보안" }
  tags:
    - "QR-Code"
    - "Signal"
    - "Phishing"
    - "Messenger"
  highlights:
    - { source: "큐싱(Quishing, QR 코드 피싱) 위협과 예방 수칙", title: "악성 URL 리디렉션·피싱 페이지·악성 앱 설치를 유도하는 변조 QR 코드 식별 및 검증" }
    - { source: "Signal '연결된 기기(Linked Devices)' 악용 공격", title: "가짜 그룹 초대·보안 경고 QR 스캔을 유도해 피해자 계정을 공격자 기기에 몰래 동기화" }
    - { source: "러시아 APT 그룹(UNC5792·UNC4221) 전술 분석", title: "그룹 초대 URI 변조 및 군사용 앱(Kropyva) 위장 피싱 키트를 통한 실시간 메시지 감청 대응" }
---

{% include ai-summary-card.html %}

> 이 글은 2twodragon.com(워드프레스)에서 2025-02-22에 처음 게시된 글을 옮긴 것입니다.

<!-- wp-post-upgraded:v1 -->
## Executive Summary

> **경영진 브리핑**: 악성 QR 코드를 이용한 큐싱(Quishing) 공격 수법과 러시아 국가 배후 위협 그룹(UNC5792, UNC4221)이 보안 메신저 Signal의 '연결된 기기(Linked Devices)' QR 페어링 기능을 악용해 계정을 탈취·실시간 감청한 캠페인을 분석하고 방어 수칙을 정리합니다.

### 위험 스코어카드

| 주요 위협 및 취약점 | 위험도 | 비즈니스 영향 | 핵심 완화 조치 |
| :--- | :---: | :--- | :--- |
| **Signal '연결된 기기' 메뉴를 통한 악성 QR 스캔** | High | 단말 해킹 없이도 공격자의 데스크톱/태블릿이 보조 기기로 등록되어 모든 종단간 암호화 메시지 실시간 유출 | 외부 웹페이지의 QR 코드를 Signal 연결된 기기 스캐너로 절대 스캔 금지 |
| **오프라인 공공장소 부착 스티커형 변조 QR 코드(Quishing)** | Medium | 주차 정산·공유 킥보드·식당 주문 QR 위에 악성 스티커를 덧붙여 카드 정보 및 계정 피싱 유도 | 물리적 덧댐 여부 확인 및 스캔 후 도메인 URL 미리보기 필수 검증 |
| **이메일·메신저로 수신된 보안 경고 위장 QR 코드** | High | PC 이메일 보안 게이트웨이의 URL 스캐너를 우회해 모바일 개인 기기에서 피싱 페이지 접속 유도 | 이메일 내 QR 기반 재인증 요청 무시 및 공식 웹사이트 직접 접속 |

### 핵심 아키텍처 및 보안 비교

| 영역 / 구분 | 세부 구성 및 특징 | 아키텍처·보안 영향 | 실무 권장 기준 |
| :--- | :--- | :--- | :--- |
| **일반 카메라 QR 피싱 (Quishing)** | 공공장소 덧붙임 스티커 또는 이메일 내 이미지 QR | 가짜 로그인 페이지 접속 및 악성 APK/프로필 다운로드 유도 | URL 미리보기 확인, 출처 불명 QR 스캔 금지 |
| **UNC5792 (Signal 그룹 초대 위장)** | 합법적 Signal 그룹 초대 페이지를 모방하되 QR에 기기 연결 URI(`sgnl://linkdevice`) 삽입 | 사용자가 그룹 가입으로 오인해 스캔하면 공격자 기기가 계정에 페어링됨 | Signal 설정 > 연결된 기기 목록에서 미승인 기기 즉시 연결 해제 |
| **UNC4221 (군사용 앱 Kropyva 위장)** | 우크라이나 포병 앱 Kropyva 테마 피싱 페이지와 악성 JS 페이로드 결합 | 군사 요원의 Signal 계정 동기화 및 위치·연락처 데이터 실시간 탈취 | 민감 직무자 모바일 MDM 보호 및 앱 내 기기 연결 시 생체 재인증 확인 |

QR 코드는 정말 편리하지만, 스캔 전 반드시 주의해야 할 점들이 있어요. 안전하지 않은 QR 코드는 악성 웹사이트 접속, 악성 소프트웨어 설치, 피싱 공격 등 여러 위험을 내포하고 있답니다. 😱

![QR Code Scan and Signal Security image 1](/assets/images/2025-02-22-QR_Code_Scan_And_Signal_Security.jpg)

## QR 코드 스캔 안전 수칙

1.  확실한 출처에서 제공된 QR 코드만 스캔하세요.
    - 출처 확인
    - 의심스러운 장소나 출처가 불분명한 코드는 피하는 것이 좋습니다. 🚫
2.  랜딩 페이지 검토
    - 스캔 후 연결되는 페이지가 안전한지 먼저 확인하세요.
    - 모바일 친화적이라도 의심스러운 내용이 있다면 바로 나가세요. 🔍
3.  보안 도구 활용
    - 멀웨어 스캐너 기능이 포함된 QR 코드 리더 앱을 사용하면 더욱 안전합니다.
    - 공용 Wi‑Fi 사용 시 VPN을 활용해 보세요. 🌐
4.  QR 코드의 외관 확인
    - 코드 주변에 충분한 여백이 있는지, 복잡한 디자인 요소가 섞여 있지 않은지 확인해보세요.
    - 디자인에 혼동이 있다면 스캔 전에 주의 깊게 살펴보세요. 👀
5.  악의적인 QR 코드의 위험 인지
    - 피싱 공격: 가짜 웹사이트로 유도해 로그인 정보나 신용카드 정보를 탈취할 수 있어요.
    - 악성 소프트웨어 설치: 기기에 멀웨어를 설치해 개인정보 유출 및 기기 제어 위험이 있습니다.
    - 개인 정보 유출 및 금융 사기: 위치 정보, 브라우저 기록 등 중요한 데이터가 노출될 수 있어요. ⚠️

## 안전 팁

- 신뢰할 수 없는 곳이나 이메일/문자 메시지로 전달된 QR 코드는 절대 스캔하지 마세요!
- 언제나 최신 보안 앱과 VPN으로 내 디바이스를 보호하세요. 🔒

![QR Code Scan and Signal Security image 2](/assets/images/wp/qr-code-scan-signal/qr-code-scan-signal-2.png)

## Signal 사용자 주목!

최근 러시아 위협 행위자들이 Signal의 “연결된 기기” 기능을 악용하는 정교한 공격 기법이 포착되었어요. 이들은 합법적인 Signal 그룹 초대나 보안 경고처럼 위장한 악성 QR 코드를 통해 피해자의 계정을 공격자 제어 기기에 연결시키며, 메시지를 실시간으로 가로채는 위험한 수법을 사용하고 있습니다. 😨

## 공격 방식 & 주요 특징

- 정교한 위장: 합법적인 그룹 초대나 보안 메시지로 위장해 사용자가 안심하고 스캔하도록 유도합니다.
  - 일부 공격은 특수 군사 애플리케이션을 모방한 피싱 페이지에 악성 QR 코드를 삽입해 표적화 공격을 진행합니다.

- 실시간 메시지 가로채기: 피해자의 기기를 손상시키지 않고, 공격자가 제어하는 기기로 Signal 계정을 연결해 메시지를 실시간으로 가로채는 기술이 사용됩니다.
- 전술의 다양화: 광범위 캠페인에서는 가짜 그룹 초대나 보안 경고를 활용하고, 표적화 공격에서는 군사 애플리케이션 모방 피싱 페이지와 악성 JavaScript 페이로드를 배포해 사용자 정보 및 위치 데이터를 탈취합니다. ⚠️

## 주요 위협 행위자: UNC5792 & UNC4221

- UNC5792: Signal 그룹 초대장을 변조하여 합법적인 리디렉션 코드를 악성 URI로 교체, 피해자의 계정을 공격자 제어 기기에 연결합니다.
- UNC4221: 우크라이나 군사 요원을 대상으로 Kropyva 포병 유도 애플리케이션을 모방한 맞춤형 피싱 키트를 사용하며, Kropyva 테마 피싱 페이지에 악성 QR 코드를 삽입해 사용자 정보와 위치 데이터를 수집합니다.

## 안전 수칙

- Signal의 연결된 기기 기능 사용 시 항상 주의 깊게 확인하세요.
- 정기적으로 보안 업데이트 및 앱 검증을 통해 계정을 보호하세요. 🔐

## 출처

1\. Hackers Exploit Signal’s Linked Devices Feature to Hijack Accounts via Malicious QR Codes <https://thehackernews.com/2025/02/hackers-exploit-signals-linked-devices.html>

2\. Russian phishing campaigns exploit Signal’s device-linking feature <https://www.bleepingcomputer.com/news/security/russian-phishing-campaigns-exploit-signals-device-linking-feature/>

3\. Google report warns of Russian threat groups targeting Signal Messenger <https://siliconangle.com/2025/02/19/google-report-warns-russian-threat-groups-targeting-signal-messenger/>

4\. Russian State Hackers Target Signal to Spy on Ukrainians <https://www.infosecurity-magazine.com/news/russian-hackers-signal-spy/>

5\. Google: Russia targeting users of encrypted messaging app Signal <https://www.washingtontimes.com/news/2025/feb/19/google-russia-targeting-users-encrypted-messaging-app-signal/>

이 게시글을 통해 QR 코드 스캔과 Signal 사용 시 발생할 수 있는 위험 요소들을 미리 파악하고, 안전한 디지털 생활을 유지하시길 바랍니다! 😊
---

## 실무 적용 및 아키텍처 보강 가이드

### Signal '연결된 기기(Linked Devices)' 페어링 원리와 악용 구조

Signal은 종단간 암호화(E2EE)를 제공하지만 사용자가 직접 [설정 > 연결된 기기 > 새 기기 연결] 스캐너로 QR 코드(`sgnl://linkdevice?uuid=...`)를 스캔하면 새 보조 기기에 메시지 수신 권한을 위임하므로, 그룹 초대나 웹 로그인 화면의 QR을 절대 기기 연결 메뉴로 스캔해서는 안 됩니다.

### 이메일 보안 게이트웨이를 우회하는 엔터프라이즈 큐싱(Quishing) 방어

공격자는 텍스트 URL 필터를 우회하기 위해 'Microsoft 365 MFA 재설정' 등의 명목으로 이메일 본문이나 PDF 첨부파일에 QR 이미지를 삽입하므로, 이메일 보안 솔루션에 이미지 내 QR 디코딩·샌드박스 검사 기능을 활성화해야 합니다.

### 모바일 기기에서 QR 스캔 시 도메인 검증 습관화

스마트폰 기본 카메라로 QR을 비출 때 자동 리디렉션 옵션을 끄고 화면에 표시되는 전체 도메인 주소(단축 URL 여부, 타이포스쿼팅 여부)를 먼저 육안으로 확인합니다.

### 연결된 세션 정기 감사 및 Signal 등록 잠금(Registration Lock)

Signal, WhatsApp, Telegram 등 모든 메신저의 [연결된 기기 / 활성 세션] 메뉴를 주 1회 점검하여 본인이 등록하지 않은 데스크톱 세션이 있다면 즉시 연결을 끊고 등록 잠금 PIN을 활성화합니다.

### 운영 점검 및 검증 매트릭스

| 점검 단계 | 검증 대상 | 권장 검증 방법 | 목표 상태 |
| :--- | :--- | :--- | :--- |
| **1단계: 큐싱(Quishing, QR 코드 피싱) 위협과 예방 수칙** | 핵심 설정 및 정책 정합성 | `큐싱(Quishing, QR 코드 피싱) 위협과 예방 수칙` 설정 감사 및 자동화 스캔 | 악성 URL 리디렉션·피싱 페이지·악성 앱 설치를 유도하는 변조 QR 코드 식별 및 검증 |
| **2단계: Signal '연결된 기기(Linked Devices)' 악용 공격** | 핵심 설정 및 정책 정합성 | `Signal '연결된 기기(Linked Devices)' 악용 공격` 설정 감사 및 자동화 스캔 | 가짜 그룹 초대·보안 경고 QR 스캔을 유도해 피해자 계정을 공격자 기기에 몰래 동기화 |
| **3단계: 러시아 APT 그룹(UNC5792·UNC4221) 전술 분석** | 핵심 설정 및 정책 정합성 | `러시아 APT 그룹(UNC5792·UNC4221) 전술 분석` 설정 감사 및 자동화 스캔 | 그룹 초대 URI 변조 및 군사용 앱(Kropyva) 위장 피싱 키트를 통한 실시간 메시지 감청 대응 |

## 실무 적용 체크리스트

- [ ] Signal 앱의 [설정 > 연결된 기기] 메뉴를 즉시 열어 본인이 직접 연결하지 않은 낯선 기기가 등록되어 있는지 확인하고 즉시 해제한다
- [ ] 웹사이트의 그룹 초대나 본인 인증을 요구하는 QR 코드를 메신저의 '새 기기 연결(Link a Device)' 스캐너로 절대 스캔하지 않는다
- [ ] Signal의 등록 잠금(Registration Lock) PIN을 활성화하여 SIM 스와핑이나 번호 도용을 통한 계정 재등록을 차단한다
- [ ] 스마트폰 카메라 설정에서 QR 코드 스캔 시 자동 웹사이트 열기를 비활성화하고 이동 전 전체 도메인 URL을 먼저 확인한다
- [ ] 기업 이메일 보안 게이트웨이에서 본문 및 첨부 PDF 내 QR 코드를 디코딩하여 악성 피싱 URL을 검사하는 정책을 활성화한다

### 연관 기술 가이드

- [개인정보 보호 및 Passkey 설정 가이드]({% post_url 2024-12-25-Privacy_Protection_And_Passkey_Setup_Guide %})
- [SKT BPFDoor부터 SIM 스와핑까지 – 최신 사이버 위협 완벽 분석 및 통합 대응 전략]({% post_url 2025-04-25-SKT_BPFDoor_And_SIM_Swapping_Threat_Analysis %})
