---
layout: post
title: "Datadog 기능 완벽 정리 (DevSecOps,Cloud SIEM, APM)"
date: 2025-03-14 07:52:00 +0900
last_modified_at: 2025-03-13T14:58:04+09:00
categories: [devsecops, security]
tags: [Datadog, Cloud-SIEM, APM, Observability]
excerpt: "오늘날 대부분의 기업은 클라우드 환경으로 빠르게 전환하고 있습니다. 하지만, 이러한 클라우드 전환은 편리함과 효율성뿐 아니라 복잡성 및 보안 위험이라는 새로운 과제도 함께 가져옵니다. 이에 따라 조직들은 더 많은 가시성과 높은 수준의 보안을 제공하는 Datadog 과 같은 통합 모니터링 플랫폼에 주목하고 있습니다."
description: "오늘날 대부분의 기업은 클라우드 환경으로 빠르게 전환하고 있습니다. 하지만, 이러한 클라우드 전환은 편리함과 효율성뿐 아니라 복잡성 및 보안 위험이라는 새로운 과제도 함께 가져옵니다. 이에 따라 조직들은 더 많은 가시성과 높은 수준의 보안을 제공하는 Datadog 과 같은 통합 모니터링 플랫폼에 주목하고 있습니다."
keywords: [Datadog, Cloud-SIEM, APM, Observability]
author: Twodragon
comments: true
image: /assets/images/2025-03-14-Datadog_Features_DevSecOps_Cloud_SIEM_APM.png
image_alt: "Datadog DevSecOps Cloud SIEM and APM"
toc: true
original_url: https://2twodragon.com/datadog-cloudsiem/
redirect_from:
  - /posts/2025/03/14/Datadog_Features_DevSecOps_Cloud_SIEM_APM/
summary_card:
  title: "Datadog 기능 완벽 정리 (DevSecOps,Cloud SIEM, APM)"
  period: "2025-03-14"
  audience: "SRE, DevSecOps 엔지니어, 보안 관제(SOC) 및 클라우드 운영팀"
  categories:
    - { class: "devsecops", label: "DevSecOps" }
    - { class: "security", label: "보안" }
  tags:
    - "Datadog"
    - "Cloud-SIEM"
    - "APM"
    - "Observability"
  highlights:
    - { source: "통합 풀스택 옵저버빌리티(APM·인프라·로그)", title: "분산 트레이싱(APM), 인프라 메트릭, 로그 상관 분석을 단일 플랫폼으로 통합" }
    - { source: "Datadog Cloud SIEM & CSM 보안 내재화", title: "실시간 로그 기반 위협 탐지 규칙(Detection Rules)과 클라우드 보안 형상 관리(CSPM) 결합" }
    - { source: "GitHub Actions 및 DevSecOps 파이프라인 통합", title: "CI/CD 파이프라인 가시성 확보 및 배포 직후 에러율·보안 이벤트 자동 상관 분석" }
---

{% include ai-summary-card.html %}

> 이 글은 2twodragon.com(워드프레스)에서 2025-03-14에 처음 게시된 글을 옮긴 것입니다.

<!-- wp-post-upgraded:v1 -->
## Executive Summary

> **경영진 브리핑**: Datadog을 활용한 클라우드 인프라 모니터링, 분산 APM 트레이싱, 로그 관리뿐만 아니라 Cloud SIEM 및 CSM(Cloud Security Management)을 결합해 DevSecOps 파이프라인과 런타임 보안 관제를 통합하는 아키텍처를 정리합니다.

### 위험 스코어카드

| 주요 위협 및 취약점 | 위험도 | 비즈니스 영향 | 핵심 완화 조치 |
| :--- | :---: | :--- | :--- |
| **애플리케이션 로그 내 개인정보(PII) 및 토큰 평문 수집** | High | APM 트레이스나 로그 페이로드에 JWT·비밀번호·카드번호가 포함되어 컴플라이언스 위반 | Datadog Agent 마스킹 규칙 및 Sensitive Data Scanner 활성화 |
| **로그·커스텀 메트릭 무분별 수집에 따른 비용 급증** | Medium | 디버그 로그 및 고카디널리티(High-Cardinality) 태그 전량 인덱싱으로 월 과금 폭증 | Logging without Limits 제외 필터 및 인덱스 보존 기간 차등화 |
| **인프라 모니터링과 보안(SIEM) 사일로 분리** | Medium | 배포 장애와 보안 침해 징후(비정상 API 호출, 컨테이너 권한 상승) 간 상관 분석 지연 | 통합 태그(env, service, version) 기반 APM-SIEM 단일 컨텍스트 연동 |

### 핵심 아키텍처 및 보안 비교

| 영역 / 구분 | 세부 구성 및 특징 | 아키텍처·보안 영향 | 실무 권장 기준 |
| :--- | :--- | :--- | :--- |
| **Infrastructure & NPM** | 호스트, 컨테이너(EKS), 네트워크 플로우 실시간 메트릭 수집 | 리소스 병목 및 마이크로서비스 간 네트워크 지연 즉시 가시화 | Datadog Agent DaemonSet 및 AWS 통합 연동 |
| **APM (분산 트레이싱)** | 요청 단위 End-to-End Flame Graph, DB 쿼리 지연, 에러 추적 | 코드 배포 버전별(version 태그) 성능 저하 및 예외 발생 지점 특정 | dd-trace SDK 계측 및 Unified Service Tagging |
| **Log Management** | 수집(Ingest)과 인덱싱(Index)을 분리한 Logging without Limits | 평시에는 아카이브(S3)에 저비용 보관하고 침해 사고 시 Rehydration 분석 | Sensitive Data Scanner로 민감 정보 자동 마스킹 |
| **Cloud SIEM & CSM** | CloudTrail·애플리케이션 로그 기반 위협 탐지 및 CSPM 컴플라이언스 점검 | 공격자 IP의 브루트포스·권한 상승 및 클라우드 설정 오류 실시간 경보 | Out-of-the-Box 탐지 룰 및 Slack/PagerDuty 웹훅 연동 |

오늘날 대부분의 기업은 클라우드 환경으로 빠르게 전환하고 있습니다. 하지만, 이러한 클라우드 전환은 편리함과 효율성뿐 아니라 복잡성 및 보안 위험이라는 새로운 과제도 함께 가져옵니다. 이에 따라 조직들은 더 많은 가시성과 높은 수준의 보안을 제공하는 **Datadog**과 같은 통합 모니터링 플랫폼에 주목하고 있습니다.

![Datadog DevSecOps Cloud SIEM and APM image 1](/assets/images/2025-03-14-Datadog_Features_DevSecOps_Cloud_SIEM_APM.png)

이번 포스팅에서는 **Datadog의 주요 기능**을 소개하고, 특히 **DevSecOps 환경 구축**, **GitHub Actions 통합**, **Cloud SIEM을 활용한 보안 강화**, 그리고 <strong>애플리케이션 성능 모니터링(APM)</strong>에 대해 집중적으로 알아보겠습니다.

---

## Datadog이란?

**Datadog**은 하나의 플랫폼에서 **애플리케이션 모니터링(APM), 인프라 모니터링, 보안(SIEM), 로그 분석, 통합 관리** 등을 제공하는 클라우드 기반 통합 모니터링 솔루션입니다.

Datadog는 다양한 클라우드 환경(AWS, Azure, GCP 등) 및 컨테이너 환경(Kubernetes 등), DevOps 툴(GitHub, Jenkins 등)과도 긴밀하게 통합되어, 모든 인프라와 애플리케이션을 단일 플랫폼에서 관리할 수 있습니다.

---

## Datadog 주요 기능 살펴보기

## 주요 기능 요약

- **통합 인프라 모니터링**
- **애플리케이션 성능 모니터링(APM)**
- **Cloud SIEM을 통한 보안 위협 탐지**
- **GitHub Actions와의 긴밀한 통합**
- **로그 수집 및 분석**
- **효율적인 리소스 관리 및 비용 최적화**

---

## 1. DevSecOps 환경과 Datadog의 역할

**DevSecOps**는 소프트웨어 개발, 운영, 보안을 통합하여 보안을 개발 초기부터 반영하는 문화입니다. Datadog는 DevSecOps 환경을 구축하기 위한 다음과 같은 필수 기능을 제공합니다.

- 코드 배포 단계부터 **실시간 보안 점검**
- 코드 품질 및 취약성에 대한 즉각적인 피드백 제공
- 보안 위협을 즉시 탐지하고 알림을 통해 신속한 대응 지원

특히 Datadog의 Code Analysis 및 Cloud SIEM 기능을 통해 DevSecOps 환경의 보안과 운영 품질을 크게 향상할 수 있습니다.

---

## 2. GitHub Actions와 Datadog의 강력한 통합

GitHub Actions는 코드 배포 자동화를 간편하게 지원하는 GitHub 내장 CI/CD 도구입니다. GitHub Actions와 Datadog를 통합하면 다음과 같은 장점을 얻을 수 있습니다:

- **배포 직후 성능 지표 및 보안 상태 즉각 모니터링**
- 성능 저하나 오류 발생 시 즉각적인 알림 및 대응 가능
- CI/CD 과정에서 발생 가능한 보안 문제를 실시간 감지하여 DevSecOps 프로세스 효율 극대화

GitHub Actions와 Datadog의 통합은 배포 과정의 자동화뿐 아니라, 배포 후 즉각적인 보안 및 성능 모니터링을 가능하게 하여 조직의 DevSecOps 전략에 필수적인 요소입니다.

---

## 2. Datadog의 Cloud SIEM – 보안 위협 탐지 및 대응

Datadog의 **Cloud SIEM(Security Information and Event Management)** 기능은 클라우드 환경의 보안 위협을 실시간으로 감지하고 분석할 수 있는 기능입니다.

**✅ Datadog Cloud SIEM의 주요 기능:**

- AWS, Azure, Google Cloud 서비스와의 즉각적인 연동으로 실시간 위협 탐지
- AWS CloudTrail, IAM 활동, API 호출 등을 실시간으로 모니터링하고 비정상 활동을 즉시 탐지
- **통합 대시보드**를 통해 보안 상태를 한눈에 확인하고 대응 가능
- 자동 알림 설정을 통해 사고 발생 시 신속한 대응 가능

## Datadog Cloud SIEM을 통한 보안 강화 전략

- 감사 로그 분석을 통한 사용자 활동 추적 및 비정상적인 접근 탐지
- 의심스러운 행동 및 이상 탐지를 기반으로 자동화된 경고 설정
- 내부 사용자 행동 및 API 접근 기록을 투명하게 관리하여 규정 준수(GDPR, ISO 27001, SOC 2 등)를 충족

---

## 3. Datadog APM(애플리케이션 성능 모니터링)의 활용법

Datadog APM(Application Performance Monitoring)은 애플리케이션의 성능을 실시간으로 추적하고 문제를 빠르게 진단할 수 있는 기능입니다. Datadog APM은 다음과 같은 장점을 제공합니다:

- **실시간 성능 추적**: API 요청의 응답 시간, 에러율, DB 쿼리 성능 등을 상세하게 모니터링
- **트레이싱(Tracing)**: 애플리케이션 내부 코드 단위로 성능 및 오류 분석 가능
- **성능 이상 시 즉각 알림**을 통해 장애 예방 및 빠른 문제 해결 지원
- 애플리케이션 성능 병목 지점을 정확히 파악하여 최적화에 도움 제공

![Datadog DevSecOps Cloud SIEM and APM image 2](/assets/images/wp/datadog-cloudsiem/datadog-cloudsiem-2.png)

## Datadog APM 사용 시 기대 효과

- 애플리케이션의 성능 문제를 코드 레벨에서 빠르게 진단하여 문제 해결 시간을 단축
- 사용자 경험 향상 및 서비스 가용성 증대
- 운영 효율성 및 신속한 배포 사이클 확보 가능

---

## 4. Datadog 감사 로그 및 리소스 관리

## 감사 로그의 중요성

Datadog는 조직 내에서 발생하는 모든 활동을 감사 로그(Audit Logs)로 기록합니다.

- 감사 로그는 API 요청, 인프라 변경, 보안 정책 변경 등 모든 활동을 기록하여 보안 사고 발생 시 원인을 신속히 추적 가능
- GDPR, ISO27001, SOC2와 같은 규정 준수에도 필수적

## 효율적인 리소스 관리(Integration)

Datadog와 AWS Integration을 통해 리소스 사용 현황을 한눈에 파악하고, 비효율적인 자원 낭비를 사전에 방지할 수 있습니다.

- 자원 낭비 및 비용 급증을 즉시 발견하고 알림
- 사용하지 않는 리소스나 비효율적인 설정을 즉각 개선하여 비용 절감 가능

---

## Datadog를 통한 완벽한 DevSecOps 구현 가이드 (정리)

Datadog는 클라우드 기반의 다양한 기능을 통해 조직의 DevSecOps 전략에 필수적인 역할을 수행합니다. 이를 종합적으로 활용하면 다음과 같은 이점을 얻을 수 있습니다:

- **DevSecOps 전략 강화**: CI/CD 단계부터 성능 및 보안 관리 가능
- **GitHub Actions 통합**: 배포 즉시 실시간 성능 및 보안 상태 파악
- **Cloud SIEM 활용한 보안 강화**: 실시간 위협 탐지 및 대응 능력 확보
- **APM을 통한 성능 최적화**: 애플리케이션 문제를 빠르게 해결하고 서비스 안정성 강화
- **효율적인 리소스 관리 및 비용 절감**: 클라우드 비용 최적화 지원

---

## 결론

Datadog은 더 이상 단순한 모니터링 툴이 아닌, **클라우드 시대의 DevSecOps를 위한 필수 플랫폼**으로 자리매김했습니다. 애플리케이션 성능 관리(APM), 보안 탐지 및 대응(Cloud SIEM), 효율적인 리소스 관리 기능 등을 통해 조직의 클라우드 환경 운영과 보안 수준을 크게 개선할 수 있습니다.

지금 Datadog과 함께 더 안전하고 효율적인 클라우드 환경을 만들어보세요!
---

## 실무 적용 및 아키텍처 보강 가이드

### Unified Service Tagging(`env`, `service`, `version`) 표준화

모든 컨테이너와 서버, CI/CD 배포 파이프라인에 `env`, `service`, `version` 3대 표준 태그를 강제하면 APM 에러 급증 시 해당 시간대의 인프라 메트릭, 로그, Cloud SIEM 보안 시그널을 클릭 한 번으로 교차 추적할 수 있습니다.

### Sensitive Data Scanner를 통한 민감 정보 마스킹

외부로 전송되는 로그 스트림에서 이메일, 신용카드 번호, AWS Access Key, JWT 토큰을 정규식과 컨텍스트 규칙으로 실시간 탐지하여 해싱 또는 마스킹 처리함으로써 ISMS-P 및 GDPR 요구사항을 충족합니다.

### Cloud SIEM 탐지 규칙(Threshold, Anomaly, Impossible Travel)

AWS CloudTrail의 콘솔 로그인 이벤트와 IAM 변경 로그를 Datadog Cloud SIEM에 연동하여 불가능한 이동(Impossible Travel), MFA 없는 루트 로그인, 대량 S3 버킷 정책 변경을 즉시 탐지합니다.

### Logging without Limits 기반 비용 최적화

모든 로그는 저비용 S3 아카이브로 라우팅하여 법정 보관 의무를 충족하고, 실시간 검색과 SIEM 탐지에 필요한 핵심 보안·에러 로그만 인덱싱하여 옵저버빌리티 비용을 최적화합니다.

### 운영 점검 및 검증 매트릭스

| 점검 단계 | 검증 대상 | 권장 검증 방법 | 목표 상태 |
| :--- | :--- | :--- | :--- |
| **1단계: 통합 풀스택 옵저버빌리티(APM·인프라·로그)** | 핵심 설정 및 정책 정합성 | `통합 풀스택 옵저버빌리티(APM·인프라·로그)` 설정 감사 및 자동화 스캔 | 분산 트레이싱(APM), 인프라 메트릭, 로그 상관 분석을 단일 플랫폼으로 통합 |
| **2단계: Datadog Cloud SIEM & CSM 보안 내재화** | 핵심 설정 및 정책 정합성 | `Datadog Cloud SIEM & CSM 보안 내재화` 설정 감사 및 자동화 스캔 | 실시간 로그 기반 위협 탐지 규칙(Detection Rules)과 클라우드 보안 형상 관리(CSPM) 결합 |
| **3단계: GitHub Actions 및 DevSecOps 파이프라인 통합** | 핵심 설정 및 정책 정합성 | `GitHub Actions 및 DevSecOps 파이프라인 통합` 설정 감사 및 자동화 스캔 | CI/CD 파이프라인 가시성 확보 및 배포 직후 에러율·보안 이벤트 자동 상관 분석 |

## 실무 적용 체크리스트

- [ ] 모든 마이크로서비스와 컨테이너에 Unified Service Tagging(env, service, version)이 일관되게 적용되어 있는지 확인한다
- [ ] Datadog Sensitive Data Scanner 또는 에이전트 log_processing_rules를 구성해 로그 내 API 키와 개인정보(PII)를 자동 마스킹한다
- [ ] AWS CloudTrail 및 EKS Audit 로그를 Datadog Cloud SIEM에 연동하고 권한 상승·비정상 로그인 탐지 룰을 활성화한다
- [ ] 인덱싱 제외 필터(Exclusion Filters)와 S3 로그 아카이브를 분리 설정하여 불필요한 헬스체크 로그 인덱싱 비용을 절감한다
- [ ] GitHub Actions 배포 파이프라인과 Datadog CI Visibility를 연동하여 배포 직후 에러율 급증 시 즉시 알림을 받도록 구성한다

### 연관 기술 가이드

- [CSPM과 Datadog AWS 보안 가이드: 자동화된 보안 설정 검증 및 컴플라이언스 모니터링]({% post_url 2026-01-14-CSPM_DataDog_AWS_Security_Guide_Automated_Security_Setup_Verification_And_Compliance_Monitoring %})
- [클라우드 보안 8기 5주차: AWS Control Tower·SCP 기반 거버넌스와 Datadog SIEM]({% post_url 2025-12-24-Cloud_Security_Course_8Batch_5Week_AWS_Control_TowerSCP_Based_Governance_And_Datadog_SIEM_Cloudflare_Security %})
