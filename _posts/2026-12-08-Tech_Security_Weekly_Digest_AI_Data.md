---
layout: post
title: "2026년 12월 08일 주간 보안 다이제스트: 제로데이·AI 에이전트·클라우드 (26건)"
date: 2026-12-08 20:00:04 +0900
last_modified_at: 2026-12-08T20:00:04+09:00
categories: [security, devsecops]
tags: [Security-Weekly, DevSecOps, Cloud-Security, Weekly-Digest, 2026, AI, Go]
excerpt: "‘HashiCorp, CI 공격 이후 Terraform 및 Vault’ 소식 · ‘WhatsApp, 종단간 암호화 유지한 채 기기 내 사기 탐지 기능’ 소식이 부각된 2026년 12월 08일 보안 다이제스트 — 26건의 이슈와 실행 가능한 대응 액션을 정리합니다. 실무 체크리스트에 패치 적용 항목을 함께 정리했습니다."
description: "2026년 12월 08일 보안 뉴스 요약. The Hacker News, BleepingComputer 등 26건을 분석하고 HashiCorp, CI 공격 이후, WhatsApp 등 DevSecOps 대응 포인트를 정리합니다. 주간 보안 위협 동향과 실무 대응 방안을 한곳에서 확인하세요."
keywords: [Security-Weekly, DevSecOps, Cloud-Security, Weekly-Digest, 2026, AI, Go]
author: Twodragon
comments: true
image: /assets/images/2026-12-08-Tech_Security_Weekly_Digest_AI_Data.svg
image_alt: "보안 다이제스트 표지 (2026년 12월 8일): 제로데이와 AI 에이전트 관련 주요 소식 요약 이미지"
toc: true
summary_card:
  title: "2026년 12월 08일 주간 보안 다이제스트: 제로데이·AI 에이전트·클라우드 (26건)"
  period: "2026년 12월 08일 (24시간)"
  audience: "보안 담당자, DevSecOps 엔지니어, SRE, 클라우드 아키텍트"
  categories:
    - { class: "security", label: "보안" }
    - { class: "devsecops", label: "DevSecOps" }
  tags:
    - "Security-Weekly"
    - "AI"
    - "Go"
    - "2026"
  highlights:
    - { source: "The Hacker News", title: "HashiCorp, CI 공격 이후 Terraform 및 Vault 자동 업그레이드 중단 권고" }
    - { source: "The Hacker News", title: "WhatsApp, 종단간 암호화 유지한 채 기기 내 사기 탐지 기능 출시" }
    - { source: "The Hacker News", title: "CISA, 해커들이 이메일 계정을 노리기 위해 악용 중인 치명적 Microsoft Exchange 취약점" }
    - { source: "Google Cloud Blog", title: "기업들이 Google Cloud에서 Gemini 4 Hydrogen과 Neon으로 에이전트 작업을 확장하는" }
---

{% include ai-summary-card.html %}

---

## 서론

안녕하세요, **Twodragon**입니다.

2026년 12월 08일 기준, 지난 24시간 동안 발표된 주요 기술 및 보안 뉴스를 심층 분석하여 정리했습니다.

**수집 통계:**
- **총 뉴스 수**: 26개
- **보안 뉴스**: 5개
- **AI/ML 뉴스**: 5개
- **클라우드 뉴스**: 2개
- **DevOps 뉴스**: 4개
- **블록체인 뉴스**: 5개
- **기타 뉴스**: 5개

---

## 📊 빠른 참조

### 이번 주 하이라이트

| 분야 | 소스 | 핵심 내용 | 영향도 |
|------|------|----------|--------|
| 🔒 **Security** | The Hacker News | HashiCorp, CI 공격 이후 Terraform 및 Vault 자동 업그레이드 중단 권고 | 🟠 High |
| 🔒 **Security** | The Hacker News | WhatsApp, 종단간 암호화 유지한 채 기기 내 사기 탐지 기능 출시 | 🟡 Medium |
| 🔒 **Security** | The Hacker News | CISA, 해커들이 이메일 계정을 노리기 위해 악용 중인 치명적 Microsoft Exchange 취약점 경고 | 🔴 Critical |
| 🤖 **AI/ML** | NVIDIA AI Blog | 미국 제조업에 여러분이 필요하다고 NVIDIA 공급업체들이 말하다 | 🟠 High |
| 🤖 **AI/ML** | NVIDIA AI Blog | NVIDIA 오픈 모델, 연구자들의 다양한 분야 개척 위한 초대장 | 🟡 Medium |
| 🤖 **AI/ML** | Google AI Blog | Google과 Kaggle의 새로운 AI 평가 집중 과정에 참여하세요 | 🟡 Medium |
| ☁️ **Cloud** | Google Cloud Blog | 기업들이 Google Cloud에서 Gemini 4 Hydrogen과 Neon으로 에이전트 작업을 확장하는 방법 | 🟡 Medium |
| ☁️ **Cloud** | Google Cloud Blog | BigQuery 데이터 에이전트를 위한 CI/CD 및 AgentOps 자동화 | 🟡 Medium |
| ⚙️ **DevOps** | Docker Blog | Zed와 Claude Code에서 Docker Sandboxes를 사용하는 방법 | 🟡 Medium |
| ⚙️ **DevOps** | GitHub Engineering B | Copilot Fusion: 코딩 에이전트 1위, 비용은 3분의 1로 | 🟡 Medium |

---

## 경영진 브리핑

- **긴급 대응 필요**: CISA, 해커들이 이메일 계정을 노리기 위해 악용 중인 치명적 Microsoft Exchange 취약점 경고 등 Critical 등급 위협 1건이 확인되었습니다.
- **주요 모니터링 대상**: HashiCorp, CI 공격 이후 Terraform 및 Vault 자동 업그레이드 중단 권고, 미국 제조업에 여러분이 필요하다고 NVIDIA 공급업체들이 말하다, Danielle DiMartino Booth: 신용 경색이 2019년식 Fed 피벗을 강제할 수 있다 등 High 등급 위협 3건에 대한 탐지 강화가 필요합니다.
- 랜섬웨어 관련 위협이 확인되었으며, 백업 무결성 검증과 복구 절차 리허설을 권고합니다.

## 위험 스코어카드

| 영역 | 현재 위험도 | 즉시 조치 |
|------|-------------|-----------|
| 위협 대응 | High | 인터넷 노출 자산 점검 및 고위험 항목 우선 패치 |
| 탐지/모니터링 | High | SIEM/EDR 경보 우선순위 및 룰 업데이트 |
| 취약점 관리 | Critical | CVE 기반 패치 우선순위 선정 및 SLA 내 적용 |
| 클라우드 보안 | Medium | 클라우드 자산 구성 드리프트 점검 및 권한 검토 |

## 1. 보안 뉴스

### 1.1 HashiCorp, CI 공격 이후 Terraform 및 Vault 자동 업그레이드 중단 권고

{% include news-card.html
  title="HashiCorp, CI 공격 이후 Terraform 및 Vault 자동 업그레이드 중단 권고"
  url="https://thehackernews.com/2026/12/hashicorp-urges-users-to-pause.html"
  image="https://blogger.googleusercontent.com/img/b/R29vZ2xl/AVvXsEimfTLr9hV2X7YqF1gNxzfb63YO0bKa8rn60R2Yzn_tzYAaxfMMu82-DHHi_qOKrzwfsodvGePX2kmDp7h_bZUkayYWSkulZStqwUc_tDnKbJ-SN_1nB8snsv7tpcvwuZEZA_V1hyUxURqfKwDQ0qAcWo2S92JyYweoRm-9X4EsFxgAxGLA02eelYsRT-w/s1600/hashicorp.jpg"
  summary="HashiCorp는 자사 리포지토리에서 자동화 계정이 악용되어 자격 증명 탈취 코드가 실행된 공격 이후 새로운 소프트웨어 릴리스와 Terraform, Vault 등 제품의 자동 업그레이드를 일시적으로 중단할 것을 사용자에게 권고했다. 현재까지 공격의 영향을 받은 증거는 확인되지 않았다고 밝혔다."
  source="The Hacker News"
  severity="High"
%}

#### HashiCorp CI 공격 사건 DevSecOps 실무자 관점 분석

#### 기술적 배경 및 위협 분석

이번 사건의 핵심은 **공급망 공격(Supply Chain Attack)이 빌드 파이프라인 자체를 표적으로 삼았다**는 점입니다. 공격자는 HashiCorp의 자체 자동화 계정(CI/CD 서비스 계정)을 악용해 저장소 내에서 자격증명 탈취 코드를 실행했습니다. 이는 소스 코드나 배포 아티팩트를 변조하는 전통적 방식이 아니라, **신뢰된 자동화 주체의 권한을 도용**해 파이프라인 내부에서 악성 동작을 수행한 것입니다. CI 환경은 시크릿(레지스트리 토큰, 서명 키, 클라우드 자격증명)에 광범위하게 접근하므로, 자동화 계정이 탈취되면 릴리스 서명·배포 권한까지 연쇄적으로 위협받습니다. Terraform·Vault 같은 인프라 핵심 도구의 자동 업그레이드를 일시 중단하라는 권고는, **검증되지 않은 릴리스가 자동으로 프로덕션에 반영되는 경로를 차단**하려는 조치입니다.

#### 실무 영향 분석

- **자동 업그레이드 파이프라인 전면 재검토 필요**: Renovate/Dependabot, Helm 차트 자동 반영, Terraform provider 버전 핀 등 자동화 경로가 즉시 위험 노출면이 됩니다.
- **신뢰 경계 재설정**: "벤더 릴리스 = 신뢰"라는 가정이 깨졌으므로 체크섬·서명 검증(GPG, cosign), SBOM 대조가 필수화됩니다.
- **CI/CD 자격증명 위생 점검**: 자동화 계정의 최소 권한, 단기 토큰(OIDC), 저장소별 격리 여부를 재확인해야 합니다.
- **Vault 사용자 특별 주의**: Vault 자체 업그레이드 중단은 시크릿 관리 계층의 패치 지연으로 이어질 수 있어, 보안 패치만 선별 적용하는 예외 절차가 필요합니다.



---

### 1.2 WhatsApp, 종단간 암호화 유지한 채 기기 내 사기 탐지 기능 출시

{% include news-card.html
  title="WhatsApp, 종단간 암호화 유지한 채 기기 내 사기 탐지 기능 출시"
  url="https://thehackernews.com/2026/12/whatsapp-rolls-out-on-device-scam.html"
  image="https://blogger.googleusercontent.com/img/b/R29vZ2xl/AVvXsEgaYvApiNWZUFStiFnXfcnsLF_HMnfdj37RWGpN2GebqGyQS7zdMYAXCvs1Zgf3nP6Qz1i3JsW_1cCdormMFtLGC9r_oECQgC8KEi_dBeqHIuyuK6WL6AoYAUuxYvRpMKtHJxO67o-cFVooCgMK7Aowzhp0MBuNW9xIN0ghH3jsVT6mvWh5IZv_bM0KjpVm/s1600/whatsapp-scam.png"
  summary="WhatsApp이 선택적 기능인 Scam Alert를 출시하여 모르는 사람으로부터 받은 메시지가 사기일 가능성이 있을 때 사용자에게 경고한다. 이 기능은 채팅을 일시 중지하고 발신자의 위치나 공통 그룹 등 추가 정보를 제공하며, 종단간 암호화는 그대로 유지된다."
  source="The Hacker News"
  severity="Medium"
%}


#### 권장 조치

- 백업 시스템 정상 동작 여부 즉시 검증 (오프라인 백업 포함)
- 인시던트 대응 플레이북 점검 및 랜섬웨어 시나리오 확인
- 네트워크 세그멘테이션 상태 확인 및 횡적 이동 차단 검토
- EDR/XDR 솔루션의 랜섬웨어 탐지 정책 최신 상태 확인


---

### 1.3 CISA, 해커들이 이메일 계정을 노리기 위해 악용 중인 치명적 Microsoft Exchange 취약점 경고

{% include news-card.html
  title="CISA, 해커들이 이메일 계정을 노리기 위해 악용 중인 치명적 Microsoft Exchange 취약점 경고"
  url="https://thehackernews.com/2026/12/cisa-warns-of-critical-microsoft.html"
  image="https://blogger.googleusercontent.com/img/b/R29vZ2xl/AVvXsEjczKcOw_f18-h0YDeAKCTW4W4qU7zNAIQ0Fm4dX3P6bzMqGRecHaHdkksO3ddGK2HQNh6RojZqYYOGR4WqUKtzN4xPKhGwZaSbBMs0qZQaUj96ksGa6_SVsV9vDpYq73F6ry7DA-sHSKQTYwVoqNyeQsOXVJJECfc6WOxPESuuSmPWN9OAiJx37JvkuoUT/s1600/cisa-ex.jpg"
  summary="CISA가 Microsoft Exchange의 스푸핑 취약점(CVE-2026-145693, CVSS 9.3)을 실제 악용 증거를 근거로 KEV 목록에 추가했다. 공격자들은 이 결함을 이용해 이메일 계정을 겨냥한 표적 공격을 수행하고 있다."
  source="The Hacker News"
  severity="Critical"
%}

#### CISA, Microsoft Exchange 치명적 취약점 경고 분석

#### 기술적 배경 및 위협 분석

CVE-2026-145693(CVSS 9.3)은 Exchange Server의 스푸핑 취약점으로, CISA가 KEV 카탈로그에 등재했다는 점은 **실제 공격자에 의한 능동적 익스플로잇이 확인**되었음을 의미한다. 스푸핑 취약점은 인증·신뢰 경계를 우회해 공격자가 정당한 사용자나 서버로 위장할 수 있게 하며, Exchange라는 특성상 메일 계정 탈취, 내부 피싱 확산, BEC(Business Email Compromise)로 직결될 수 있다. KEV 등재는 단순 패치 권고가 아니라 **연방기관 대상 강제 패치 기한**이 부여됨을 뜻하며, 민간 조직도 사실상 동일한 긴급도를 적용해야 하는 신호다. Exchange는 인터넷 노출형 온프레미스 자산이 많아 공격 표면이 넓고, 과거 ProxyLogon·ProxyShell 사례처럼 패치 지연 시 대규모 침해로 이어진 전례가 있다.

#### 실무 영향 분석

DevSecOps 관점에서 핵심 리스크는 **자산 가시성 공백**이다. Exchange는 컨테이너·IaC 파이프라인 밖의 레거시 인프라로 관리되는 경우가 많아 SBOM/CMDB에 누락되기 쉽고, 이 경우 스캐너가 취약점을 탐지하지 못한다. 또한 Exchange 패치는 서비스 중단과 콜드 리부팅을 수반해 변경관리(CAB) 승인 지연이 발생하며, "패치 전 익스플로잇" 구간이 길어진다. CI/CD 파이프라인에 Exchange 구성 검증(예: EOMT, HealthChecker)을 통합하지 않았다면 배포 후 회귀 탐지도 어렵다. 아울러 KEV 등재 취약점은 컴플라이언스 리포트(예: PCI-DSS, ISO 27001)에서 즉시 결함으로 집계되므로, 패치 SLA 준수 여부가 감사 리스크로 직결된다.



#### MITRE ATT&CK 매핑

```yaml
mitre_attack:
  tactics:
    - T1203  # Exploitation for Client Execution
```

---

## 2. AI/ML 뉴스

### 2.1 미국 제조업에 여러분이 필요하다고 NVIDIA 공급업체들이 말하다

{% include news-card.html
  title="미국 제조업에 여러분이 필요하다고 NVIDIA 공급업체들이 말하다"
  url="https://blogs.nvidia.com/blog/reindustrializing-america-advanced-semiconductors-supply-chains/"
  image="https://blogs.nvidia.com/wp-content/uploads/2026/12/26gtc-dc-dc61328-rrb-2-reindustrializing-america-advanced-semiconductors_DAN16502-1-842x450.jpg"
  summary="NVIDIA의 공급업체들은 미국 제조업에 인력이 필요하다고 강조하며, 첫 삽을 뜨기 전에 공장 건설과 운영을 시뮬레이션으로 검증하고 로봇이 사람과 협업해 자동차부터 슈퍼컴퓨터까지 생산하는 새로운 산업혁명이 진행 중이라고 설명했습니다."
  source="NVIDIA AI Blog"
  severity="High"
%}


---

### 2.2 NVIDIA 오픈 모델, 연구자들의 다양한 분야 개척 위한 초대장

{% include news-card.html
  title="NVIDIA 오픈 모델, 연구자들의 다양한 분야 개척 위한 초대장"
  url="https://blogs.nvidia.com/blog/neurips-open-models-research/"
  image="https://blogs.nvidia.com/wp-content/uploads/2026/12/agentic-ai-social-neurips-corp-blog-1920x1080-6014689-1-842x450.jpg"
  summary="NVIDIA가 세계 최고 머신러닝 학회 중 하나인 NeurIPS에서 연구자들이 직접 소유하고 응용할 수 있는 open models을 공개하며 각 분야의 난제 해결을 지원한다. 이번 학회는 12월 12일 토요일까지 시드니에서 열리며 애틀랜타 등지에서 위성 행사도 진행된다."
  source="NVIDIA AI Blog"
  severity="Medium"
%}


---

### 2.3 Google과 Kaggle의 새로운 AI 평가 집중 과정에 참여하세요

{% include news-card.html
  title="Google과 Kaggle의 새로운 AI 평가 집중 과정에 참여하세요"
  url="https://blog.google/innovation-and-ai/technology/developers-tools/kaggle-ai-evaluation-intensive-course-january-2027/"
  image="https://storage.googleapis.com/gweb-uniblog-publish-prod/images/Kaggle_Technical-Overlay_Benchm.max-600x600.format-webp.webp"
  summary="Google과 Kaggle이 새로운 AI Evaluation Intensive 프로그램 참가자를 모집한다. 관심 있는 사람은 이 과정을 통해 AI 평가 역량을 키울 수 있다."
  source="Google AI Blog"
  severity="Medium"
%}


---

## 3. 클라우드 & 인프라 뉴스

### 3.1 기업들이 Google Cloud에서 Gemini 4 Hydrogen과 Neon으로 에이전트 작업을 확장하는 방법

{% include news-card.html
  title="기업들이 Google Cloud에서 Gemini 4 Hydrogen과 Neon으로 에이전트 작업을 확장하는 방법"
  url="https://cloud.google.com/blog/products/ai-machine-learning/gemini-4-hydrogen-and-gemini-4-neon-on-google-cloud/"
  summary="Google Cloud에서 Gemini 4 Hydrogen과 Gemini 4 Neon 출시 이후 기업들의 에이전트 프로덕션 도입이 빠르게 증가해 출시 규모가 Gemini 3 Pro의 두 배 이상을 기록했습니다. Google은 고객들이 이 모델들을 실제로 활용하는 사례를 통해 Hydrogen과 Neon을 최대한 활용하는 방법을 공유했습니다."
  source="Google Cloud Blog"
  severity="Medium"
%}


---

### 3.2 BigQuery 데이터 에이전트를 위한 CI/CD 및 AgentOps 자동화

{% include news-card.html
  title="BigQuery 데이터 에이전트를 위한 CI/CD 및 AgentOps 자동화"
  url="https://cloud.google.com/blog/products/data-analytics/how-to-build-cicd-pipelines-for-bigquery-data-agents/"
  image="https://storage.googleapis.com/gweb-cloudblog-publish/images/1_-_End-to-end_AgentOps_CI-CD_architecture.max-1000x1000.png"
  summary="BigQuery의 Conversational Analytics가 GA되면서 도메인 전문가와 분석가가 몇 분 만에 노코드 데이터 에이전트를 구축·게시할 수 있게 되었습니다. 다만 이러한 에이전트를 기업 전반의 프로덕션에 배포하려면 수동 콘솔 업데이트 이상의 작업이 필요합니다."
  source="Google Cloud Blog"
  severity="Medium"
%}


---

## 4. DevOps & 개발 뉴스

### 4.1 Zed와 Claude Code에서 Docker Sandboxes를 사용하는 방법

{% include news-card.html
  title="Zed와 Claude Code에서 Docker Sandboxes를 사용하는 방법"
  url="https://www.docker.com/blog/docker-sandboxes-claude-code-in-zed/"
  summary="Docker Sandboxes에서 Zed와 Claude Code를 함께 사용하는 방법을 다룬다. ACP로 샌드박스에 연결하면 에이전트가 호스트 Docker 대신 microVM 안에서 컨테이너를 빌드하고 실행한다."
  source="Docker Blog"
  severity="Medium"
%}


---

### 4.2 Copilot Fusion: 코딩 에이전트 1위, 비용은 3분의 1로

{% include news-card.html
  title="Copilot Fusion: 코딩 에이전트 1위, 비용은 3분의 1로"
  url="https://blog.github.com/ai-and-ml/copilot-fusion-1-among-coding-agents-at-one-third-the-cost/"
  image="https://blog.github.com/media/blog/copilot-fusion-1-among-coding-agents-at-one-third-the-cost/header.png"
  summary="GitHub의 Copilot Fusion은 에이전틱 코딩 작업의 매 턴마다 모델과 워크플로, 추론 강도를 자동으로 선택하는 시스템으로, Artificial Analysis Coding Agent Index에서 1위를 차지했습니다. 또한 3분의 1 수준의 비용으로 최고 성능을 달성했습니다."
  source="GitHub Engineering Blog"
  severity="Medium"
%}


---

### 4.3 .NET AI 스택으로 Jellyfin에 시맨틱 검색 추가

{% include news-card.html
  title=".NET AI 스택으로 Jellyfin에 시맨틱 검색 추가"
  url="https://devblogs.microsoft.com/dotnet/jellyfin-semantic-search-dotnet-ai-stack/"
  image="https://devblogs.microsoft.com/dotnet/wp-content/uploads/sites/10/2026/12/jellyfin-semantic-search-thumbnail.webp"
  summary="Jellyfin 12에 얇은 플러그인과 교체 가능한 소형 .NET AI 빌딩 블록을 적용해 시맨틱 검색을 추가하는 방법을 스캔한 책과 검색 쿼리 과정을 통해 설명합니다. 이 내용은 .NET Blog에 게시된 글입니다."
  source="Microsoft .NET Blog"
  severity="Medium"
%}


---

## 5. 블록체인 뉴스

### 5.1 Danielle DiMartino Booth: 신용 경색이 2019년식 Fed 피벗을 강제할 수 있다

{% include news-card.html
  title="Danielle DiMartino Booth: 신용 경색이 2019년식 Fed 피벗을 강제할 수 있다"
  url="https://bitcoinmagazine.com/videos/danielle-dimartino-booth-freezing-credit-could-force-a-2019-style-fed-pivot"
  image="https://img.youtube.com/vi/jnNEFqoOw84/hqdefault.jpg"
  summary="前Fed 관계자 Danielle DiMartino Booth는 신용 시장이 얼어붙는 조짐이 Fed 정책 입안자들에게 가장 중요한 이슈라고 지적했다. 그녀는 이러한 신용 경색이 2019년과 유사한 Fed의 정책 전환을 강제할 수 있다고 전망했다."
  source="Bitcoin Magazine"
  severity="High"
%}


---

### 5.2 사토시의 재산과 Bitcoin의 포스트 양자 논쟁

{% include news-card.html
  title="사토시의 재산과 Bitcoin의 포스트 양자 논쟁"
  url="https://bitcoinmagazine.com/videos/satoshis-fortune-bitcoins-post-quantum-debate"
  image="https://img.youtube.com/vi/TTMhTDakkDY/hqdefault.jpg"
  summary="Bitcoin 매거진의 패트릭 그린이 사토시의 재산과 Bitcoin의 포스트-퀀텀 논쟁을 다룬 글을 게재했다. 해당 글은 Bitcoin 매거진에 처음 등장한 콘텐츠로, 사토시의 막대한 보유량과 양자 컴퓨팅 이후 시대의 Bitcoin 보안 문제를 논의한다."
  source="Bitcoin Magazine"
  severity="Medium"
%}


---

### 5.3 Peter Tchir: Quantum 매도세 이후 스트레스 드러내는 Strategy의 STRC

{% include news-card.html
  title="Peter Tchir: Quantum 매도세 이후 스트레스 드러내는 Strategy의 STRC"
  url="https://bitcoinmagazine.com/videos/peter-tchir-strategys-strc-showing-stress-after-quantum-selloff"
  image="https://img.youtube.com/vi/C-56CqKySNE/hqdefault.jpg"
  summary="Academy Securities의 Peter Tchir는 기록적인 Bitcoin 청산 이후 디지털 자산 treasury 기업들이 레버리지 거래로 인해 ”약간의 문제”가 있다고 지적하며 Strategy의 STRC가 스트레스를 보이고 있다고 말했습니다. 해당 내용은 Bitcoin Magazine에 Patrick Green이 작성한 글에서 처음 보도되었습니다."
  source="Bitcoin Magazine"
  severity="Medium"
%}


---

## 6. 기타 주목할 뉴스

| 제목 | 출처 | 핵심 내용 |
|------|------|----------|
| [에이전트, 개념부터 같이 정리해봐요 - 워크플로와 하네스, 도구](https://d2.naver.com/helloworld/3643442) | 네이버 D2 | 2025년부터는 '에이전트', 2026년 들어서는 '하네스(harness)'라는 말을 저와 동료들이 일상에서 아무렇지 않게 쓰고 있습니다. 그런데 대화를 이어 가다 보면 각자 머릿속에 그리는 그림이 다르다는 것을 여러 번 느꼈습니다 |
| [Pinterest가 수천 개의 A/B 실험 전반에서 안전 측정을 확장하는 방법](https://medium.com/pinterest-engineering/how-pinterest-scales-safety-measurement-across-thousands-of-a-b-experiments-1d588b772f1e?source=rss----4c5a5f6279b6---4) | Pinterest Engineering | Pinterest는 이미 생산 중인 라벨로 한 번 보정하고 그 보정을 실험 전반에 재사용함으로써 추가 라벨링 비용 없이 수백 개의 실험군과 글로벌 세그먼트에서 콘텐츠 유병률을 매일 측정할 수 있게 했다. 이를 통해 수천 개의 A/B 실험에 걸친 안전성 측정을 확장한다 |
| [첫 책을 만드는 데 사용한 기술 스택](https://news.hada.io/topic?id=38600&utm_source=geeknews&utm_medium=rss&utm_campaign=news) | GeekNews (긱뉴스) | 첫 책 Refactoring English 는 기성 도구만으로 집필하려던 계획과 달리, 맞춤형 Markdown 컴파일러와 린터, 시각적 비교 도구, 폰트 생성 빌드 시스템까지 개발하며 완성함 Markdown → AsciiDoc → Asciidoctor 변환으로 익숙한 문법을 유지하면서 PDF, EPUB, HTML을 생성하고, 예시 상자와 페이지 나눔 등이 확인되었습니다. |


---

## 7. 트렌드 분석

| 트렌드 | 관련 뉴스 수 | 주요 키워드 |
|--------|-------------|------------|
| **기타** | 10건 | 기타 주제 |
| **AI/ML** | 3건 | Google AI Blog 관련 동향, Meta Engineering Blog 관련 동향, Microsoft .NET Blog 관련 동향 |
| **클라우드 보안** | 1건 | Google Cloud Blog 관련 동향 |
| **컨테이너/K8s** | 1건 | Docker Blog 관련 동향 |

이번 주기의 핵심 트렌드는 **AI/ML**(3건)입니다. Google AI Blog 관련 동향, Meta Engineering Blog 관련 동향 등이 주요 이슈입니다. 

---

## 실무 체크리스트

### P0 (즉시)

- [ ] **CISA, 해커들이 이메일 계정을 노리기 위해 악용 중인 치명적 Microsoft Exchange 취약점 경고** (CVE-2026-145693) 관련 긴급 패치 및 영향도 확인
- [ ] **Australia Post, 500만 고객에 영향 미치는 데이터 유출 공개** 관련 긴급 패치 및 영향도 확인

### P1 (7일 내)

- [ ] **HashiCorp, CI 공격 이후 Terraform 및 Vault 자동 업그레이드 중단 권고** 관련 보안 검토 및 모니터링
- [ ] **미국 제조업에 여러분이 필요하다고 NVIDIA 공급업체들이 말하다** 관련 보안 검토 및 모니터링
- [ ] **Meta가 Velox를 Linux Foundation에 기여합니다** 관련 보안 검토 및 모니터링

### P2 (30일 내)

- [ ] **미국 제조업에 여러분이 필요하다고 NVIDIA 공급업체들이 말하다** 관련 AI 보안 정책 검토
- [ ] 클라우드 인프라 보안 설정 정기 감사

## 관련 포스트 및 참고 자료

- 2026년 12월 07일 주간 보안 다이제스트: {% post_url 2026-12-07-Tech_Security_Weekly_Digest_Data_AI_Go_Security %}
- 2026년 12월 06일 주간 보안 다이제스트: {% post_url 2026-12-06-Tech_Security_Weekly_Digest_Rust_Go_AI_Security %}
- 2026년 12월 05일 주간 보안 다이제스트: {% post_url 2026-12-05-Tech_Security_Weekly_Digest_Apple_AWS_Azure_API %}

| 리소스 | 링크 | 용도 |
|--------|------|------|
| CISA KEV | [cisa.gov/known-exploited-vulnerabilities-catalog](https://www.cisa.gov/known-exploited-vulnerabilities-catalog) | 실제 악용 확인된 취약점 목록 — 패치 우선순위 기준 |
| MITRE ATT&CK | [attack.mitre.org](https://attack.mitre.org/) | 공격 전술·기법 매핑 — 탐지 룰 설계 |
| FIRST EPSS | [first.org/epss](https://www.first.org/epss/) | 취약점 악용 확률 점수 — CVSS 보완 |
| The Hacker News | [thehackernews.com](https://thehackernews.com) | 본문 3건 인용 |
| NVIDIA AI Blog | [blogs.nvidia.com](https://blogs.nvidia.com) | 본문 2건 인용 |
| Google AI Blog | [blog.google](https://blog.google) | 본문 1건 인용 |
| Google Cloud Blog | [cloud.google.com](https://cloud.google.com) | 본문 2건 인용 |
| Docker Blog | [docker.com](https://www.docker.com) | 본문 1건 인용 |
| GitHub Engineering Blog | [blog.github.com](https://blog.github.com) | 본문 1건 인용 |
| Microsoft .NET Blog | [devblogs.microsoft.com](https://devblogs.microsoft.com) | 본문 1건 인용 |
| Bitcoin Magazine | [bitcoinmagazine.com](https://bitcoinmagazine.com) | 본문 3건 인용 |

---

## 🔗 관련 포스트

<!-- related-posts:v1 -->

- [2026년 12월 07일 주간 보안 다이제스트: AI 에이전트·클라우드·BYOVD EDR (19건)](/posts/2026/12/07/Tech_Security_Weekly_Digest_Data_AI_Go_Security/) — 2026-12-07
- [2026년 12월 05일 주간 보안 다이제스트: 제로데이·클라우드·패치 (30건)](/posts/2026/12/05/Tech_Security_Weekly_Digest_Apple_AWS_Azure_API/) — 2026-12-05
- [2026년 12월 06일 주간 보안 다이제스트: 클라우드·제로데이·패치 (21건)](/posts/2026/12/06/Tech_Security_Weekly_Digest_Rust_Go_AI_Security/) — 2026-12-06

---

**작성자**: Twodragon
