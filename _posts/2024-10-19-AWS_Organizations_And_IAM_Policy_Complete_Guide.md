---
layout: post
title: "AWS Organizations & IAM 정책 완벽 가이드"
date: 2024-10-19 10:04:36 +0900
last_modified_at: 2024-10-19T15:59:23+09:00
categories: [cloud, security]
tags: [AWS, Organizations, IAM, SCP]
excerpt: "AWS Organizations 는 여러 AWS 계정을 중앙에서 관리할 수 있는 필수 도구입니다! 대규모 조직에서 팀과 프로젝트를 체계적으로 관리하고, 보안과 비용 관리를 통합적으로 할 수 있어요."
description: "AWS Organizations 는 여러 AWS 계정을 중앙에서 관리할 수 있는 필수 도구입니다! 대규모 조직에서 팀과 프로젝트를 체계적으로 관리하고, 보안과 비용 관리를 통합적으로 할 수 있어요."
keywords: [AWS, Organizations, IAM, SCP]
author: Twodragon
comments: true
image: /assets/images/2024-10-19-AWS_Organizations_And_IAM_Policy_Complete_Guide.png
image_alt: "AWS Organizations and IAM Policy Guide"
toc: true
original_url: https://2twodragon.com/aws-org-iam-guide/
summary_card:
  title: "AWS Organizations & IAM 정책 완벽 가이드"
  period: "2024-10-19"
  audience: "클라우드 보안 아키텍트, 멀티 계정 거버넌스 담당자, CISO 조직"
  categories:
    - { class: "cloud", label: "클라우드" }
    - { class: "security", label: "보안" }
  tags:
    - "AWS"
    - "Organizations"
    - "IAM"
    - "SCP"
  highlights:
    - { source: "AWS Organizations 계층 구조", title: "Root·OU(Organizational Unit)·Account 3단계 계층으로 대규모 멀티 계정 통합 관리" }
    - { source: "SCP(Service Control Policy) 가드레일", title: "조직 및 OU 단위의 최대 허용 권한 한계를 설정해 하위 계정의 보안 일탈 원천 차단" }
    - { source: "IAM 4대 정책 유형 조합 아키텍처", title: "아이덴티티 기반·리소스 기반·SCP·권한 경계(Permissions Boundary) 교차 평가 모델" }
---

{% include ai-summary-card.html %}

> 이 글은 2twodragon.com(워드프레스)에서 2024-10-19에 처음 게시된 글을 옮긴 것입니다.

<!-- wp-post-upgraded:v1 -->
## Executive Summary

> **경영진 브리핑**: 대규모 엔터프라이즈 AWS 환경에서 AWS Organizations, Control Tower, IAM Identity Center(SSO)를 결합해 멀티 계정 거버넌스를 수립하고, SCP·권한 경계·리소스 정책을 조합하여 최소 권한 아키텍처를 구현하는 방법을 다룹니다.

### 위험 스코어카드

| 주요 위협 및 취약점 | 위험도 | 비즈니스 영향 | 핵심 완화 조치 |
| :--- | :---: | :--- | :--- |
| **관리 계정(Management Account)에 워크로드 배포** | High | SCP가 적용되지 않는 관리 계정 침해 시 조직 내 전체 멤버 계정 장악 위험 | 관리 계정은 빌링·거버넌스 전용으로 격리하고 워크로드 배포 금지 |
| **SCP 없이 멤버 계정에 AdministratorAccess 부여** | High | 멤버 계정 관리자가 CloudTrail·GuardDuty를 임의로 비활성화하거나 미승인 리전 사용 가능 | 보안 에이전트 비활성화 금지 및 허용 리전 제한 SCP 적용 |
| **CI/CD 파이프라인 Role의 권한 상승(Privilege Escalation)** | Medium | 배포 파이프라인이 자기보다 높은 권한의 IAM Role을 생성·연결할 위험 | IAM Permissions Boundary를 강제하여 생성 가능한 최대 권한 제한 |

### 핵심 아키텍처 및 보안 비교

| 영역 / 구분 | 세부 구성 및 특징 | 아키텍처·보안 영향 | 실무 권장 기준 |
| :--- | :--- | :--- | :--- |
| **아이덴티티 기반 정책 (Identity-based)** | IAM 사용자, 그룹, 역할(Role) | 해당 주체가 수행할 수 있는 허용/거부 작업을 직접 부여 | 애플리케이션 Role 및 직무별 최소 권한 부여 |
| **리소스 기반 정책 (Resource-based)** | S3 버킷, KMS 키, SQS, IAM Role Trust Policy | 리소스 측에서 교차 계정(Cross-Account) 또는 특정 주체의 접근 허용 | 교차 계정 데이터 레이크(S3) 접근 제어 |
| **서비스 제어 정책 (SCP)** | AWS Organizations OU 및 멤버 계정 | 권한을 직접 부여하지 않고 계정 내 모든 주체의 최대 허용 경계 설정 | 미승인 리전 차단, 보안 로깅 삭제 방지 가드레일 |
| **권한 경계 (Permissions Boundary)** | IAM 사용자 또는 역할(Role) | 해당 주체가 가질 수 있는 최대 유효 권한의 상한선 정의 | 개발자·CI/CD가 생성하는 신규 Role의 권한 상승 방지 |

🔑 **AWS Organizations**는 여러 AWS 계정을 중앙에서 관리할 수 있는 필수 도구입니다! 대규모 조직에서 팀과 프로젝트를 체계적으로 관리하고, 보안과 비용 관리를 통합적으로 할 수 있어요.

![AWS Organizations and IAM Policy Guide image 1](/assets/images/2024-10-19-AWS_Organizations_And_IAM_Policy_Complete_Guide.png)

## AWS Organizations의 3가지 기본 구성 요소:

1.  **Root**: 조직 계층의 최상단. 모든 계정 관리는 여기서 시작됩니다.
2.  **OU (Organizational Unit)**: 팀별, 프로젝트별 계정을 그룹화! **SCP**로 접근 권한을 중앙에서 제어할 수 있어요. 🔒
3.  **Account**: AWS 리소스를 직접 사용하는 기본 계정.

## SCP (Service Control Policy)란?

특정 **OU**나 **계정**에 적용되는 권한 정책으로, 하위 계정까지 일관된 권한 관리가 가능합니다. 📋

특정 서비스나 작업에 대한 액세스를 제한할 때 매우 유용해요!

## 왜 AWS Organizations을 선택해야 할까요?

1.  **중앙 관리**: 여러 계정을 그룹화해 일관된 관리 가능! 👩‍💻
2.  **세밀한 권한 제어**: SCP로 서비스별 접근을 통제! 🔐
3.  **통합 결제**: 여러 계정의 비용을 한 번에 관리 💳
4.  **보안 강화**: CloudTrail, Security Hub로 모든 계정의 보안을 중앙에서 관리 🛡️

## 효율적 관리 도구:

- **AWS Control Tower** 🏢
  - 계정을 안전하게 설정하고 규정을 자동으로 적용! **Landing Zone**과 **가드레일**로 보안을 유지.
- **AWS Identity Center (SSO)** 🔑
  - 한 번의 인증으로 여러 계정에 접근! 보안은 더 철저하게! 🙌
- **IAM Permission Set** 🎯
  - 팀별, 역할별 권한을 사전에 정의해 간편하게 관리.
- **Okta 연동** 🔐
  - IAM과 함께 사용해 보안 강화를 위한 사용자 관리 및 MFA 적용!

---

## IAM 정책 유형, 어떻게 활용할까?

1.  **아이덴티티 기반 정책**: 사용자의 작업을 세밀하게 제어하고 관리할 때 사용됩니다.
2.  **리소스 기반 정책**: S3 버킷과 같은 AWS 리소스에 직접 연결하여 다른 계정과 안전하게 공유할 때 유용해요!
3.  **서비스 제어 정책 (SCP)**: AWS 계정 및 조직 단위에 일괄적인 보안 규정을 적용하고 관리.
4.  **권한 경계**: IAM 역할이나 사용자에게 부여되는 최대 권한을 제한해 과도한 권한을 방지!

![AWS Organizations and IAM Policy Guide image 2](/assets/images/wp/aws-org-iam-guide/aws-org-iam-guide-2.png)

이 이미지는 Example Corp 조직에서 두 개의 AWS 계정을 활용한 애플리케이션 아키텍처를 보여줍니다. <strong>Application Account(111111111111)</strong>와 <strong>Data Lake Account(222222222222)</strong>라는 두 계정이 있으며, 각 팀이 역할을 담당하여 관리합니다. 여기서 CI/CD 파이프라인과 EC2 애플리케이션, 그리고 두 개의 S3 버킷이 포함되어 있습니다.

## 설명:

1.  **Example Corp Organization**: Example Corp 전체 조직을 나타냅니다. 이 조직에는 여러 AWS 계정이 포함되어 있으며, 조직 단위로 관리됩니다.
2.  **Workloads Organizational Unit (OU)**: 이 조직 단위 내에 애플리케이션과 데이터 레이크 계정이 속해 있습니다. 각 계정은 특정 작업을 수행하도록 구성되었습니다.
3.  **Application Team**: 애플리케이션 팀은 애플리케이션 계정과 데이터 레이크 계정에서 애플리케이션 배포와 관리를 담당합니다.
4.  **CI/CD Pipeline**: 애플리케이션 계정 내에서 지속적인 통합 및 배포(CI/CD)를 담당하는 파이프라인입니다. 이 파이프라인은 Amazon EC2 애플리케이션에 필요한 자원을 배포하고 관리합니다.
5.  **Amazon EC2 Application**: 애플리케이션 계정에 배포된 EC2 인스턴스에서 실행되는 애플리케이션입니다. 이 애플리케이션은 DOC-EXAMPLE-BUCKET1과 DOC-EXAMPLE-BUCKET2라는 두 S3 버킷에 액세스합니다.
6.  **DOC-EXAMPLE-BUCKET1 & DOC-EXAMPLE-BUCKET2**: 애플리케이션 계정(111111111111)에 위치한 DOC-EXAMPLE-BUCKET1과 데이터 레이크 계정(222222222222)에 위치한 DOC-EXAMPLE-BUCKET2는 S3 버킷으로, EC2 애플리케이션에서 데이터를 저장하거나 읽는 데 사용됩니다.
7.  **Central Cloud Team**: 중앙 클라우드 팀은 전체 보안 및 권한 관리, 그리고 정책을 설정하고 관리하는 역할을 맡고 있습니다. 중앙 클라우드 팀은 모든 계정에서 일관된 보안 가이드를 제공합니다.

이 아키텍처는 여러 팀이 AWS 환경에서 협업하여 중앙 보안 정책(SCP) 및 권한 경계를 관리하면서 애플리케이션을 효율적으로 배포하고 관리하는 방법을 보여줍니다.

이 정책들을 적절히 조합해 AWS 환경에서 효율적인 관리와 보안을 유지하세요!

더 많은 정보는 [IAM 정책 가이드](https://aws.amazon.com/ko/blogs/security/iam-policy-types-how-and-when-to-use-them/)에서 확인할 수 있어요! 📚✨
---

## 실무 적용 및 아키텍처 보강 가이드

### IAM 정책 교차 평가 로직(Policy Evaluation Logic)

최종 권한은 SCP, 권한 경계, 아이덴티티 기반 정책의 교집합(Intersection)으로 결정되며, 어느 한 곳이라도 명시적 거부(`Explicit Deny`)가 존재하면 즉시 요청이 차단됩니다.

### 필수 예방적 SCP 가드레일 설계

모든 프로덕션 OU에는 ① CloudTrail·GuardDuty·Security Hub 비활성화 금지, ② 허용된 리전 외 API 호출 차단, ③ 루트 사용자 액세스 키 생성 및 실행 차단 SCP를 필수로 연결합니다.

### IAM Identity Center(SSO) 및 외부 IdP(Okta) 연동

개별 계정에 IAM User를 생성하는 대신 Okta 등 외부 IdP와 AWS IAM Identity Center를 SCIM·SAML로 연동하고 Permission Set으로 임시 세션 권한만 할당합니다.

### 교차 계정(Cross-Account) S3 액세스 아키텍처

Application 계정(111111111111)의 EC2 Role이 Data Lake 계정(222222222222)의 S3 버킷에 접근할 때는 아이덴티티 정책과 S3 버킷 리소스 정책 양쪽에 명시적 Allow가 설정되어야 합니다.

### 운영 점검 및 검증 매트릭스

| 점검 단계 | 검증 대상 | 권장 검증 방법 | 목표 상태 |
| :--- | :--- | :--- | :--- |
| **1단계: AWS Organizations 계층 구조** | 핵심 설정 및 정책 정합성 | `AWS Organizations 계층 구조` 설정 감사 및 자동화 스캔 | Root·OU(Organizational Unit)·Account 3단계 계층으로 대규모 멀티 계정 통합 관리 |
| **2단계: SCP(Service Control Policy) 가드레일** | 핵심 설정 및 정책 정합성 | `SCP(Service Control Policy) 가드레일` 설정 감사 및 자동화 스캔 | 조직 및 OU 단위의 최대 허용 권한 한계를 설정해 하위 계정의 보안 일탈 원천 차단 |
| **3단계: IAM 4대 정책 유형 조합 아키텍처** | 핵심 설정 및 정책 정합성 | `IAM 4대 정책 유형 조합 아키텍처` 설정 감사 및 자동화 스캔 | 아이덴티티 기반·리소스 기반·SCP·권한 경계(Permissions Boundary) 교차 평가 모델 |

## 실무 적용 체크리스트

- [ ] AWS Organizations 관리 계정(Management Account)에서 프로덕션 워크로드를 분리하고 보안·감사 전용 위임 관리자 계정을 구성한다
- [ ] 모든 OU에 CloudTrail·GuardDuty 비활성화 방지 및 미승인 리전 차단 SCP 가드레일이 적용되어 있는지 확인한다
- [ ] 개별 계정의 장기 IAM User를 제거하고 IAM Identity Center(SSO) 및 Okta MFA 연동으로 전환한다
- [ ] CI/CD 파이프라인이 IAM Role을 생성·수정할 때 반드시 Permissions Boundary를 첨부하도록 정책으로 강제한다
- [ ] 교차 계정 S3 버킷 정책에서 Principal을 와일드카드(*) 대신 특정 계정·IAM Role ARN 또는 aws:PrincipalOrgID 조건으로 제한한다

### 연관 기술 가이드

- [클라우드 보안 8기 5주차: AWS Control Tower·SCP 기반 거버넌스와 Datadog SIEM]({% post_url 2025-12-24-Cloud_Security_Course_8Batch_5Week_AWS_Control_TowerSCP_Based_Governance_And_Datadog_SIEM_Cloudflare_Security %})
- [AWS 클라우드 보안 완벽 가이드: IAM부터 EKS까지 보안 아키텍처]({% post_url 2026-01-14-AWS_Cloud_Security_Complete_Guide_IAMFrom_EKSTo_Security_Architecture %})
