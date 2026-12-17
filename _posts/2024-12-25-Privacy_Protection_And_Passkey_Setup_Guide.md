---
layout: post
title: "개인정보 보호 및 Passkey 설정 가이드"
date: 2024-12-25 09:49:00 +0900
last_modified_at: 2025-02-27T15:36:14+09:00
categories: [security]
tags: [Passkey, Privacy, Authentication]
excerpt: "공용 PC 사용 후 개인정보를 보호하고 Passkey를 활용하여 안전한 인증 환경을 구축하는 방법을 안내드립니다. Passkey는 비밀번호를 대체하는 차세대 인증 기술로, 사용 편의성과 보안성을 동시에 제공합니다."
description: "공용 PC 사용 후 개인정보를 보호하고 Passkey를 활용하여 안전한 인증 환경을 구축하는 방법을 안내드립니다. Passkey는 비밀번호를 대체하는 차세대 인증 기술로, 사용 편의성과 보안성을 동시에 제공합니다."
keywords: [Passkey, Privacy, Authentication]
author: Twodragon
comments: true
image: /assets/images/2024-12-25-Privacy_Protection_And_Passkey_Setup_Guide.png
image_alt: "Privacy Protection and Passkey Setup Guide"
toc: true
original_url: https://2twodragon.com/passkey/
summary_card:
  title: "개인정보 보호 및 Passkey 설정 가이드"
  period: "2024-12-25"
  audience: "보안 엔지니어, IAM/인증 시스템 설계자, 개인정보 보호에 관심 있는 사용자"
  categories:
    - { class: "security", label: "보안" }
  tags:
    - "Passkey"
    - "Privacy"
    - "Authentication"
  highlights:
    - { source: "FIDO2/WebAuthn 기반 Passkey 원리", title: "비밀번호 대신 공개키 암호화와 생체 인증(Touch ID·Face ID)·PIN을 결합한 피싱 저항성 인증" }
    - { source: "macOS Safari 및 Chrome 설정 절차", title: "iCloud 키체인 및 Google 비밀번호 관리자 연동을 통한 멀티 디바이스 Passkey 동기화" }
    - { source: "공용 PC에서의 Passkey 보안 수칙", title: "공용 기기 로컬 Passkey 등록 금지 및 스마트폰 QR 교차 기기 인증(Cross-Device Auth) 활용" }
---

{% include ai-summary-card.html %}

> 이 글은 2twodragon.com(워드프레스)에서 2024-12-25에 처음 게시된 글을 옮긴 것입니다.

<!-- wp-post-upgraded:v1 -->
## Executive Summary

> **경영진 브리핑**: 비밀번호 유출과 피싱 공격을 원천 차단하는 FIDO2/WebAuthn 표준 기반 차세대 인증 기술인 패스키(Passkey)의 작동 원리와 macOS·Chrome 환경별 설정 방법, 그리고 공용 PC 이용 시 교차 기기 인증 보안 수칙을 안내합니다.

### 위험 스코어카드

| 주요 위협 및 취약점 | 위험도 | 비즈니스 영향 | 핵심 완화 조치 |
| :--- | :---: | :--- | :--- |
| **공용 PC에서 로컬 Passkey 생성 및 등록** | High | 공용 기기의 로컬 프로필이나 브라우저에 Passkey가 저장되어 타인이 계정 접근 가능 | 공용 PC에서는 Passkey 등록을 절대 금지하고 스마트폰 QR 인증만 사용 |
| **Passkey 동기화 계정(Apple ID / Google)의 약한 보호** | High | 클라우드 키체인 계정이 침해되면 동기화된 Passkey에 대한 접근권 노출 위험 | Apple/Google 마스터 계정에 하드웨어 보안 키 및 강력한 2FA 적용 |
| **생체 인식 실패 대비 보조 PIN의 단순 설정** | Medium | 기기 분실 시 단순한 4자리 PIN이 추측되면 로컬 생체 인증 우회 가능 | 6자리 이상 복잡한 기기 암호/PIN 및 분실 기기 원격 초기화 설정 |

### 핵심 아키텍처 및 보안 비교

| 영역 / 구분 | 세부 구성 및 특징 | 아키텍처·보안 영향 | 실무 권장 기준 |
| :--- | :--- | :--- | :--- |
| **기존 비밀번호 (Password)** | 서버에 해시 저장, 사용자가 직접 입력 | 피싱 사이트 입력, 크리덴셜 스터핑, 키로거에 매우 취약 | 주기적 변경 부담 및 재사용 위험 |
| **SMS / OTP 2단계 인증** | 비밀번호 + 6자리 일회용 코드 입력 | 실시간 리버스 프록시 피싱(AiTM) 및 SIM 스와핑으로 우회 가능 | SMS보다 앱 OTP가 안전하나 피싱 저항성 한계 |
| **패스키 (Passkey, FIDO2)** | 기기의 Secure Enclave/TPM 내 개인키로 도메인 바인딩 서명 | 브라우저가 도메인(Origin)을 암호학적으로 검증하여 피싱 원천 차단 | 생체 인증(Touch ID/Face ID)으로 편의성과 최고 수준 보안 동시 달성 |

공용 PC 사용 후 개인정보를 보호하고 Passkey를 활용하여 안전한 인증 환경을 구축하는 방법을 안내드립니다. Passkey는 비밀번호를 대체하는 차세대 인증 기술로, 사용 편의성과 보안성을 동시에 제공합니다.

**Passkey란?** 🔑

- Passkey는 비밀번호 없이 생체 인증(지문, 얼굴 인식) 또는 장치 PIN을 사용해 계정에 로그인하는 FIDO2 기반 인증 방식입니다.
- 개인 데이터를 보호하고 피싱 및 비밀번호 유출 위험을 줄일 수 있는 차세대 인증 기술입니다.

## Passkey 설정 및 사용 방법

## 1. macOS에서 Passkey 설정 및 사용

1.  Safari에서 Passkey 지원 확인 : macOS Ventura 이상 버전에서 Safari가 Passkey를 지원하는지 확인합니다.
2.  Passkey 설정 : Passkey를 지원하는 웹사이트에서 로그인 또는 회원가입 진행하고, Passkey 설정 시 생체 인증(Face ID, Touch ID) 또는 장치 암호로 등록합니다.
3.  iCloud 키체인 활성화 🔐 : 시스템 설정 \> Apple ID \> iCloud \> 비밀번호 및 키체인을 활성화하여 Passkey를 iCloud에 동기화합니다.
4.  Safari에서 웹사이트 방문 : Passkey를 지원하는 웹사이트로 이동합니다.
5.  Passkey 로그인 선택 : 생체 인증(Touch ID, Face ID) 또는 장치 암호를 입력하여 즉시 로그인합니다.

## 2. Chrome에서 Passkey 설정 및 사용

1.  Chrome 최신 버전 확인 : Chrome이 최신 버전인지 확인하고 업데이트합니다.
2.  Passkey 지원 웹사이트 방문 : Passkey를 지원하는 사이트에서 로그인 또는 회원가입 진행.
3.  Passkey 등록 : 등록 과정에서 생체 인증(Touch ID, Face ID) 또는 장치 PIN을 사용하여 Passkey를 생성합니다.
4.  Passkey 지원 사이트 방문 : Chrome 브라우저에서 해당 사이트로 이동합니다.
5.  Passkey 선택 및 인증 : 로그인 페이지에서 Passkey를 선택하고, 생체 인증(Touch ID, Face ID) 또는 장치 PIN으로 인증합니다.

**지문 인식 보안 가이드** 🖐️

1.  고유성 : 개인의 고유한 지문 패턴을 사용하여 높은 보안을 제공합니다.
2.  편의성 : 비밀번호를 기억하지 않아도 빠르고 간단하게 인증 가능.
3.  빠른 인증 : 지문을 통한 인증은 비밀번호 입력보다 훨씬 빠릅니다.

**지문 인식 사용 시 주의사항** ⚠️

1.  정확한 등록 : 지문 등록 시 손가락이 깨끗하고 다양한 각도로 스캔되었는지 확인하세요.
2.  센서 관리 : 지문 센서를 깨끗하게 유지하고, 손상이 있는 경우 대체 손가락을 등록하세요.
3.  보조 인증 설정 : 지문 인식이 실패할 경우를 대비해 PIN 또는 패턴을 보조 인증 수단으로 설정하세요.

**공용 PC에서 Passkey 및 생체 인증 사용 시 주의사항** ⚠️

1.  Passkey 등록 피하기 : 공용 PC에서는 Passkey를 생성하거나 저장하지 마세요.
2.  자동 로그아웃 확인 : 공용 PC에서 사용 후 자동 로그아웃이 설정되었는지 확인하세요.
3.  로그인 후 흔적 삭제 : 브라우저 방문 기록 및 쿠키를 삭제하여 로그인 정보가 저장되지 않도록 하세요.
4.  로그인 보조 장치 사용 : 공용 PC에서 로그인해야 할 경우 개인 스마트폰 또는 USB 보안 키를 활용하세요.
5.  화면 잠금 활성화 : 자리를 비울 때 화면 잠금을 활성화하여 계정을 보호하세요.
    - Windows: Windows 키 + L
    - macOS: Control + Command + Q

**Passkey의 장점** 🌟

1.  비밀번호 없이 로그인 가능 : 기억할 필요 없이 생체 인증 또는 PIN을 통해 빠르고 안전한 인증 가능.
2.  강력한 보안 : 피싱 및 비밀번호 유출 위험을 크게 줄임.
3.  다양한 장치 간 연동 : macOS, iOS, Android, Chrome 등 여러 기기에서 동일한 Passkey 사용 가능.
4.  Google, Microsoft, Apple 등 주요 서비스에서 Passkey 지원.
5.  지원 사이트는 계속 확장 중이며, Passkey를 지원하는 앱과 웹사이트에서 쉽게 설정 및 사용 가능합니다.

💡 Tip: Passkey는 iCloud와 Google 계정을 통해 동기화되므로, 다른 장치에서도 동일한 인증 정보를 사용할 수 있습니다.

공용 PC 사용 후 개인 정보를 보호하려면 위 가이드를 철저히 따라주세요! 🌟✨
---

## 실무 적용 및 아키텍처 보강 가이드

### FIDO2 공개키 암호화와 피싱 저항성(Phishing-Resistant) 메커니즘

Passkey는 등록 시 서비스 도메인(RP ID)에 귀속된 공개키-개인키 쌍을 생성하여 서버에는 공개키만 저장하고 개인키는 기기 보안 칩 내부에만 보관하므로, 가짜 피싱 도메인에서는 서명 자체가 생성되지 않습니다.

### 공용 PCでの 교차 기기 인증(Cross-Device Authentication, CTAP2/hybrid)

공용 PC에서 Passkey 지원 사이트에 로그인할 때는 해당 PC에 Passkey를 생성하지 말고, 화면에 표시된 QR 코드를 개인 스마트폰 카메라로 스캔하여 블루투스 근접 검증과 스마트폰 생체 인증으로 안전하게 일회성 로그인을 수행합니다.

### iCloud 키체인 및 Google Password Manager 복구 전략

동기화형 Passkey는 기기 분실 시에도 iCloud 키체인(종단간 암호화)이나 Google 계정을 통해 새 기기에서 복원할 수 있으며, 물리적 USB 보안 키(YubiKey 등)를 백업 수단으로 함께 등록해 두면 계정 잠금을 예방할 수 있습니다.

### 생체 인증 센서 관리 및 대체 인증 수단 보호

Touch ID·Face ID 데이터는 클라우드로 전송되지 않고 기기 내 Secure Enclave에서만 비교되며, 센서 오작동에 대비해 등록하는 기기 암호(Passcode)는 생년월일 등 유추 가능한 숫자를 피해야 합니다.

### 운영 점검 및 검증 매트릭스

| 점검 단계 | 검증 대상 | 권장 검증 방법 | 목표 상태 |
| :--- | :--- | :--- | :--- |
| **1단계: FIDO2/WebAuthn 기반 Passkey 원리** | 핵심 설정 및 정책 정합성 | `FIDO2/WebAuthn 기반 Passkey 원리` 설정 감사 및 자동화 스캔 | 비밀번호 대신 공개키 암호화와 생체 인증(Touch ID·Face ID)·PIN을 결합한 피싱 저항성 인증 |
| **2단계: macOS Safari 및 Chrome 설정 절차** | 핵심 설정 및 정책 정합성 | `macOS Safari 및 Chrome 설정 절차` 설정 감사 및 자동화 스캔 | iCloud 키체인 및 Google 비밀번호 관리자 연동을 통한 멀티 디바이스 Passkey 동기화 |
| **3단계: 공용 PC에서의 Passkey 보안 수칙** | 핵심 설정 및 정책 정합성 | `공용 PC에서의 Passkey 보안 수칙` 설정 감사 및 자동화 스캔 | 공용 기기 로컬 Passkey 등록 금지 및 스마트폰 QR 교차 기기 인증(Cross-Device Auth) 활용 |

## 실무 적용 체크리스트

- [ ] Google, Apple, Microsoft, GitHub 등 주요 계정에 기존 비밀번호 대신 FIDO2 기반 Passkey를 등록한다
- [ ] macOS 및 iOS 환경에서 Passkey 동기화를 위해 iCloud 키체인과 Apple ID 2단계 인증(2FA)이 활성화되어 있는지 확인한다
- [ ] 공용 PC에서 로그인할 때는 절대 해당 PC에 새 Passkey를 저장하지 않고 개인 스마트폰 QR 스캔(다른 기기 사용) 기능을 이용한다
- [ ] 주 사용 스마트폰 분실에 대비하여 보조 디바이스 또는 하드웨어 보안 키(FIDO2 USB 키)를 백업 Passkey로 추가 등록한다
- [ ] 생체 인증을 우회할 수 있는 기기 잠금 해제 PIN/암호를 6자리 이상 영문·숫자 조합으로 강화한다

### 연관 기술 가이드

- [공용 PC 사용 후 개인정보 보호 및 보안 가이드]({% post_url 2024-12-24-Shared_PC_Privacy_And_Security_Guide %})
- [SKT BPFDoor부터 SIM 스와핑까지 – 최신 사이버 위협 완벽 분석 및 통합 대응 전략]({% post_url 2025-04-25-SKT_BPFDoor_And_SIM_Swapping_Threat_Analysis %})
