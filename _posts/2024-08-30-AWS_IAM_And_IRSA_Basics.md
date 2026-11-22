---
layout: post
title: "AWS IAM과 IRSA 이해하기"
date: 2024-08-30 01:02:37 +0900
last_modified_at: 2024-11-08T23:38:13+09:00
categories: [cloud, security]
tags: [AWS, IAM, IRSA, EKS]
excerpt: "IAM(Identity and Access Management) 는 AWS의 권한 관리 서비스로, 사용자가 특정 AWS 리소스에 접근할 수 있는 권한을 관리합니다. 간단히 말해, 누가(A) 무엇을(B) 할 수 있는지(C)를 정의하는 것입니다."
description: "IAM(Identity and Access Management) 는 AWS의 권한 관리 서비스로, 사용자가 특정 AWS 리소스에 접근할 수 있는 권한을 관리합니다. 간단히 말해, 누가(A) 무엇을(B) 할 수 있는지(C)를 정의하는 것입니다."
keywords: [AWS, IAM, IRSA, EKS]
author: Twodragon
comments: true
image: /assets/images/2024-08-30-AWS_IAM_And_IRSA_Basics.jpg
image_alt: "AWS IAM and IRSA Basics"
toc: true
original_url: https://2twodragon.com/aws-iam-and-irsa-basic/
redirect_from:
  - /posts/2024/08/30/AWS_IAM_And_IRSA_Basics/
summary_card:
  title: "AWS IAM과 IRSA 이해하기"
  period: "2024-08-30"
  audience: "클라우드 보안 엔지니어, EKS 플랫폼 운영자, DevSecOps 아키텍트"
  categories:
    - { class: "cloud", label: "클라우드" }
    - { class: "security", label: "보안" }
  tags:
    - "AWS"
    - "IAM"
    - "IRSA"
    - "EKS"
  highlights:
    - { source: "AWS IAM 권한 모델", title: "주체(Who)·리소스(What)·액션(Action) 3요소 기반 최소 권한 정책 설계" }
    - { source: "EKS IRSA 아키텍처", title: "Kubernetes ServiceAccount와 AWS IAM Role을 OIDC로 연동해 정적 Access Key 제거" }
    - { source: "STS 임시 자격 증명 로테이션", title: "kubelet이 Projected ServiceAccount 토큰을 주기적으로 갱신하여 파드에 자동 주입" }
---

{% include ai-summary-card.html %}

> 이 글은 2twodragon.com(워드프레스)에서 2024-08-30에 처음 게시된 글을 옮긴 것입니다.

<!-- wp-post-upgraded:v1 -->
## Executive Summary

> **경영진 브리핑**: Amazon EKS 워크로드에서 정적 IAM Access Key 하드코딩을 제거하고, OIDC 기반 IRSA(IAM Roles for Service Accounts)를 통해 파드 단위 최소 권한과 자동 토큰 로테이션을 구현하는 핵심 아키텍처를 정리합니다.

### 위험 스코어카드

| 주요 위협 및 취약점 | 위험도 | 비즈니스 영향 | 핵심 완화 조치 |
| :--- | :---: | :--- | :--- |
| **정적 IAM Access Key 파드 내 하드코딩** | High | 컨테이너 침해 시 영구 자격 증명 유출 및 계정 전체 확산 | IRSA 또는 EKS Pod Identity로 전환 |
| **노드 IAM Role(EC2 Instance Profile) 과다 권한** | High | 동일 노드의 모든 파드가 타 워크로드 AWS 권한을 공유 | 노드 Role 최소 권한화 및 IMDS 접근 차단 |
| **OIDC Trust Policy의 StringEquals 누락** | Medium | 동일 클러스터 내 타 네임스페이스 ServiceAccount가 Role을 도용 | sub 조건에 namespace:serviceaccount 명시 |

### 핵심 아키텍처 및 보안 비교

| 영역 / 구분 | 세부 구성 및 특징 | 아키텍처·보안 영향 | 실무 권장 기준 |
| :--- | :--- | :--- | :--- |
| **자격 증명 수명** | 정적 IAM Access Key (영구 유효) | IRSA / STS WebIdentity (기본 1~24시간 자동 갱신) | 유출 시 공격 지속 시간 최소화 |
| **권한 격리 단위** | EC2 워커 노드 단위 공유 | Kubernetes Pod / ServiceAccount 단위 격리 | 최소 권한 원칙(Least Privilege) 충족 |
| **감사 추적성** | CloudTrail에 노드 Role로 단일 기록 | CloudTrail에 파드·서비스어카운트 세션명 구분 기록 | 침해 사고 시 원인 파드 즉시 식별 |

## 1. AWS IAM(Identity and Access Management)

<strong>IAM(Identity and Access Management)</strong>는 AWS의 권한 관리 서비스로, 사용자가 특정 AWS 리소스에 접근할 수 있는 권한을 관리합니다. 간단히 말해, 누가(A) 무엇을(B) 할 수 있는지(C)를 정의하는 것입니다.

- **A(누가):** 사용자, 그룹, 역할
- **B(무엇을):** AWS 서비스, 리소스 (예: S3 버킷, EC2 인스턴스)
- **C(할 수 있는지):** 접근 권한 (예: 읽기, 쓰기, 삭제)

![AWS IAM and IRSA Basics image 1](/assets/images/2024-08-30-AWS_IAM_And_IRSA_Basics.jpg)

## 2. IRSA(IAM Roles for Service Accounts)

**IRSA**는 Kubernetes와 AWS를 통합하여 Kubernetes 파드가 AWS 리소스에 접근할 수 있도록 하는 기능입니다. Kubernetes의 서비스 어카운트(Service Account)를 AWS IAM 역할(Role)과 연결해, 파드가 필요로 하는 임시 자격 증명을 제공받아 AWS 리소스에 접근할 수 있도록 합니다.

IRSA의 장점은 Kubernetes 파드에 직접적으로 AWS 자격 증명(Access Key, Secret Key)을 하드코딩하거나 배포할 필요 없이, 안전하게 AWS 리소스에 접근할 수 있다는 점입니다.

## 3. IAM과 IRSA의 차이점

- **IAM:** 일반적으로 AWS에서 사용자가 AWS 리소스에 접근할 때 사용하는 권한 관리 시스템입니다.
- **IRSA:** Kubernetes 환경에서 파드가 AWS 리소스에 접근할 수 있도록 해주는 IAM의 확장 기능입니다. 이 기능은 Kubernetes의 서비스 어카운트를 이용해 AWS IAM 역할과 연결됩니다.

## 4. IRSA 동작 원리

IRSA가 동작하는 과정을 이해하기 쉽게 단계별로 설명하겠습니다:

1\. **서비스 어카운트와 IAM 역할 연결:**

- Kubernetes에서 특정 파드에 할당된 서비스 어카운트를 AWS IAM 역할과 연결합니다. 이 역할은 파드가 접근할 수 있는 AWS 리소스를 정의합니다.

2\. **파드 실행 시 임시 자격 증명 획득:**

- 파드가 실행되면, Kubernetes의 **kubelet**이 AWS와 통신하여 해당 파드에 할당된 IAM 역할을 기반으로 임시 자격 증명(Temporary Credentials)을 획득합니다.

3\. **파드 내에서 자격 증명 사용:**

- 획득한 임시 자격 증명은 파드 내의 특정 경로에 저장되며, 파드는 이 자격 증명을 사용해 AWS 리소스(S3, DynamoDB 등)에 접근할 수 있습니다.

4\. **토큰 로테이션:**

- 임시 자격 증명은 유효 기간이 있으며, 보통 24시간 내에 만료됩니다. kubelet은 만료 전에 새로운 자격 증명을 자동으로 갱신하여 파드에 제공하므로, 파드는 중단 없이 AWS 리소스에 접근할 수 있습니다.

## 5. IRSA 알고리즘 그림

아래는 IRSA의 동작 과정을 그림으로 표현한 알고리즘입니다.

![AWS IAM and IRSA Basics image 2](/assets/images/wp/aws-iam-and-irsa-basic/aws-iam-and-irsa-basic-2.png)

## 6. 결론

IRSA를 사용하면 Kubernetes 파드가 AWS 리소스에 안전하게 접근할 수 있습니다. 이는 Kubernetes와 AWS IAM의 기능을 결합하여 이루어지며, IAM 역할과 Kubernetes 서비스 어카운트를 연결해 사용합니다. 이 과정에서 kubelet이 임시 자격 증명을 관리하며, 파드는 이를 통해 AWS 리소스에 무중단으로 접근할 수 있습니다.

이해하기 쉽도록 정리한 알고리즘과 설명을 통해, IRSA와 IAM의 개념을 명확히 이해하는 데 도움이 되었길 바랍니다.
---

## 실무 적용 및 아키텍처 보강 가이드

### OIDC Provider 및 Trust Policy 검증

IAM Role 신뢰 정책(Trust Relationship)에서 `sts:AssumeRoleWithWebIdentity` 액션과 함께 `system:serviceaccount:<namespace>:<sa-name>` 조건을 `StringEquals`로 엄격히 제한해야 타 네임스페이스의 권한 상승을 차단할 수 있습니다.

### Projected Volume 토큰 만료 및 SDK 갱신

AWS SDK 최신 버전은 `/var/run/secrets/eks.amazonaws.com/serviceaccount/token` 경로의 토큰 파일을 매 호출 시 다시 읽어들여 kubelet이 로테이션한 새 토큰을 무중단으로 반영합니다.

### IMDSv2 홉 제한 및 노드 Role 격리

IRSA 적용 후에는 파드가 EC2 노드의 인스턴스 프로파일 권한을 우회 호출하지 못하도록 EC2 메타데이터 홉 제한(`HttpPutResponseHopLimit=1`) 또는 네트워크 정책으로 `169.254.169.254` 접근을 차단합니다.

### CloudTrail 기반 IRSA 세션 감사 모니터링

AWS CloudTrail 로그에서 `AssumeRoleWithWebIdentity` 이벤트와 `principalId`를 모니터링하여 비정상적인 리전 호출이나 권한 거부(`AccessDenied`) 급증을 실시간 탐지합니다.

### 운영 점검 및 검증 매트릭스

| 점검 단계 | 검증 대상 | 권장 검증 방법 | 목표 상태 |
| :--- | :--- | :--- | :--- |
| **1단계: AWS IAM 권한 모델** | 핵심 설정 및 정책 정합성 | `AWS IAM 권한 모델` 설정 감사 및 자동화 스캔 | 주체(Who)·리소스(What)·액션(Action) 3요소 기반 최소 권한 정책 설계 |
| **2단계: EKS IRSA 아키텍처** | 핵심 설정 및 정책 정합성 | `EKS IRSA 아키텍처` 설정 감사 및 자동화 스캔 | Kubernetes ServiceAccount와 AWS IAM Role을 OIDC로 연동해 정적 Access Key 제거 |
| **3단계: STS 임시 자격 증명 로테이션** | 핵심 설정 및 정책 정합성 | `STS 임시 자격 증명 로테이션` 설정 감사 및 자동화 스캔 | kubelet이 Projected ServiceAccount 토큰을 주기적으로 갱신하여 파드에 자동 주입 |

## 실무 적용 체크리스트

- [ ] EKS 클러스터 OIDC Provider가 IAM Identity Provider에 정상 등록되어 있는지 확인한다
- [ ] IAM Role 신뢰 정책(Trust Policy)의 sub 조건에 네임스페이스와 ServiceAccount 이름이 StringEquals로 고정되어 있는지 검증한다
- [ ] 파드 내 환경 변수(AWS_ROLE_ARN, AWS_WEB_IDENTITY_TOKEN_FILE)가 mutating webhook을 통해 정상 주입되었는지 확인한다
- [ ] 워커 노드 EC2 Instance Profile에서 애플리케이션용 S3·DynamoDB 권한을 제거하고 IMDSv2 홉 제한(1)을 적용한다
- [ ] 애플리케이션 컨테이너 내 AWS SDK 버전이 WebIdentity 토큰 자동 갱신을 지원하는지 점검한다

### 연관 기술 가이드

- [AWS 클라우드 보안 완벽 가이드: IAM부터 EKS까지 보안 아키텍처]({% post_url 2026-01-14-AWS_Cloud_Security_Complete_Guide_IAMFrom_EKSTo_Security_Architecture %})
- [클라우드 보안 8기 7주차: Docker & Kubernetes 보안 실전 가이드]({% post_url 2026-01-15-Cloud_Security_Course_8Batch_7Week_Docker_Kubernetes_Security_Practical_Guide %})
