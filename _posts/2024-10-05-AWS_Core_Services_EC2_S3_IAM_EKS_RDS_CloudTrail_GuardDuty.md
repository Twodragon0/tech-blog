---
layout: post
title: "AWS 핵심 서비스 아키텍처 가이드: 컴퓨팅(EC2·EKS·Lambda), 스토리지(S3·RDS), 보안(IAM·CloudTrail·GuardDuty)"
date: 2024-10-05 07:08:00 +0900
last_modified_at: 2024-10-05T10:08:00+09:00
categories: [cloud, security]
tags: [AWS, EC2, S3, IAM, EKS, GuardDuty]
excerpt: "클라우드를 처음 접할 때 꼭 알아야 할 AWS 핵심 서비스들! 한눈에 정리해볼게요. AWS의 다양한 서비스를 통해 더 나은 클라우드 경험을 시작해보세요! 여러분의 선택은?"
description: "클라우드를 처음 접할 때 꼭 알아야 할 AWS 핵심 서비스들! 한눈에 정리해볼게요. AWS의 다양한 서비스를 통해 더 나은 클라우드 경험을 시작해보세요! 여러분의 선택은?"
keywords: [AWS, EC2, S3, IAM, EKS, GuardDuty]
author: Twodragon
comments: true
image: /assets/images/2024-10-05-AWS_Core_Services_EC2_S3_IAM_EKS_RDS_CloudTrail_GuardDuty.jpg
image_alt: "AWS Core Services Overview"
toc: true
original_url: https://2twodragon.com/aws-services/
redirect_from:
  - /posts/2024/10/05/AWS_Core_Services_EC2_S3_IAM_EKS_RDS_CloudTrail_GuardDuty/
summary_card:
  title: "AWS 핵심 서비스 아키텍처 가이드: 컴퓨팅(EC2·EKS·Lambda), 스토리지(S3·RDS), 보안(IAM·CloudTrail·GuardDuty)"
  period: "2024-10-05"
  audience: "AWS 입문 엔지니어, 클라우드 아키텍트, 보안 운영 담당자"
  categories:
    - { class: "cloud", label: "클라우드" }
    - { class: "security", label: "보안" }
  tags:
    - "AWS"
    - "EC2"
    - "S3"
    - "IAM"
    - "EKS"
    - "GuardDuty"
  highlights:
    - { source: "컴퓨팅 & 컨테이너 계층", title: "EC2 가상 서버, EKS 관리형 쿠버네티스, Lambda 서버리스 기반 유연한 워크로드 실행" }
    - { source: "스토리지 & 데이터베이스 계층", title: "S3 객체 스토리지(11 Nines 내구성)와 RDS 관리형 관계형 DB를 통한 데이터 영속성 확보" }
    - { source: "보안·감사·위협 탐지 계층", title: "IAM 최소 권한 제어, CloudTrail API 감사 로깅, GuardDuty 지능형 위협 탐지 통합" }
---

{% include ai-summary-card.html %}

> 이 글은 2twodragon.com(워드프레스)에서 2024-10-05에 처음 게시된 글을 옮긴 것입니다.

<!-- wp-post-upgraded:v1 -->
## Executive Summary

> **경영진 브리핑**: AWS 클라우드 아키텍처를 구성하는 9대 핵심 서비스(EC2, S3, IAM, EKS, ELB, RDS, CloudTrail, GuardDuty, Lambda)의 역할과 계층별 상호작용, 보안 내재화 설계 원칙을 한눈에 정리합니다.

### 위험 스코어카드

| 주요 위협 및 취약점 | 위험도 | 비즈니스 영향 | 핵심 완화 조치 |
| :--- | :---: | :--- | :--- |
| **S3 퍼블릭 액세스 차단 미설정** | High | 버킷 정책 또는 ACL 설정 오류로 민감 데이터가 외부에 평문 노출 | 계정·버킷 단위 Block Public Access 강제 활성화 |
| **CloudTrail 다중 리전 로깅 및 무결성 검증 누락** | High | 미사용 리전에서 발생한 공격자 API 활동 추적 불가 및 로그 위변조 위험 | All-Region Trail 활성화 및 Log File Validation 적용 |
| **RDS 퍼블릭 서브넷 배치 및 암호화 미적용** | High | 외부 직접 접근 시도 노출 및 스냅샷 유출 시 평문 데이터 탈취 | 프라이빗 서브넷 격리 및 KMS 스토리지 암호화 적용 |

### 핵심 아키텍처 및 보안 비교

| 영역 / 구분 | 세부 구성 및 특징 | 아키텍처·보안 영향 | 실무 권장 기준 |
| :--- | :--- | :--- | :--- |
| **컴퓨팅 계층** | Amazon EC2, Amazon EKS, AWS Lambda | 가상 머신, 컨테이너 오케스트레이션, 이벤트 기반 서버리스 실행 | IMDSv2 강제, IRSA 적용, 실행 Role 최소 권한화 |
| **네트워크·분산 계층** | Elastic Load Balancing (ALB / NLB) | 다중 AZ 트래픽 분산 및 TLS 종료, 헬스체크 기반 장애 격리 | AWS WAF 연동, Security Group 최소 포트 개방 |
| **스토리지·DB 계층** | Amazon S3, Amazon RDS | 비정형 객체 저장소 및 자동 백업·다중 AZ 관계형 데이터베이스 | KMS 암호화, Block Public Access, 프라이빗 서브넷 배치 |
| **보안·거버넌스 계층** | AWS IAM, CloudTrail, Amazon GuardDuty | 인증·인가 제어, 전 계층 API 감사 기록, ML 기반 이상 징후 탐지 | MFA 필수화, 로그 무결성 검증, EventBridge 자동 알림 |

클라우드를 처음 접할 때 꼭 알아야 할 AWS 핵심 서비스들! 한눈에 정리해볼게요.

## 1. EC2 (Elastic Compute Cloud)

- 🖥️ **가상 서버 제공**: 원하는 만큼 서버를 생성하고 애플리케이션을 유연하게 운영할 수 있어요.
- 🔄 **자동 확장**: 트래픽에 따라 서버 수를 자동으로 늘리거나 줄일 수 있어, 비용 효율적!
- 💡 **사용 예시**: 웹사이트 호스팅, 백엔드 시스템, 데이터 처리 등 다양한 용도로 사용 가능.

## 2. S3 (Simple Storage Service)

- 📦 **클라우드 스토리지**: 파일을 안전하게 저장하고 언제 어디서든 쉽게 접근 가능!
- 🔒 **강력한 보안**: 99.999999999% 내구성을 보장해 데이터 손실 위험 없이 사용 가능.
- 💰 **저렴한 비용**: 필요한 만큼만 저장소를 사용하고 비용 절감까지 가능해요.

## 3. IAM (Identity and Access Management)

- 🔑 **접근 권한 관리**: AWS 리소스에 대한 접근을 세밀하게 제어할 수 있어 보안 강화.
- 💼 **역할 기반 액세스**: 사용자, 그룹, 역할별로 세분화된 권한 설정이 가능해요.
- 🔐 **보안 강화**: 특정 작업만 허용할 수 있어, 민감한 데이터 보호에 적합합니다.

## 4. EKS (Elastic Kubernetes Service)

- 🐳 **Kubernetes 관리형 서비스**: AWS에서 손쉽게 Kubernetes 클러스터를 운영할 수 있어요.
- 🚀 **자동 확장**: 클러스터의 리소스를 자동으로 관리하고 확장성을 보장합니다.
- 💡 **사용 예시**: 컨테이너 기반의 애플리케이션을 대규모로 배포하고 운영할 때 유리해요.

## 5. LB (Load Balancer)

- ⚖️ **트래픽 분산**: 여러 서버에 트래픽을 분산시켜 애플리케이션의 성능을 최적화할 수 있어요.
- 🌐 **다양한 유형**: Application, Network 등 다양한 로드 밸런서 옵션으로 맞춤형 설정 가능.
- 💼 **사용 예시**: 트래픽이 많은 웹사이트나 애플리케이션의 가용성을 높이는 데 필수!

## 6. RDS (Relational Database Service)

- 💾 **관리형 데이터베이스**: MySQL, PostgreSQL, Oracle 등 관계형 데이터베이스를 쉽게 설정하고 운영할 수 있어요.
- 🔄 **자동 관리**: 백업, 복구, 소프트웨어 패치 등을 자동으로 관리해 줍니다.
- 💡 **사용 예시**: 온라인 쇼핑몰, 블로그 등 데이터 중심의 애플리케이션에 적합해요.

## 7. CloudTrail

- 👀 **사용자 활동 추적**: AWS 계정에서 발생하는 모든 API 호출을 기록해 모니터링을 강화.
- 📝 **로그 저장**: 누가 어떤 작업을 했는지 추적 가능해, 보안 및 컴플라이언스 준수에 유리.
- 🔍 **사용 예시**: 보안 감사 및 이상 활동 탐지, 문제 해결 시 활용할 수 있어요.

## 8. GuardDuty

- 🛡️ **지능형 위협 탐지**: AWS 계정과 인프라에서 발생하는 보안 위협을 자동으로 탐지합니다.
- 🔍 **지속적인 모니터링**: 네트워크 및 계정 활동을 모니터링하여 비정상적인 행동을 실시간으로 감지.
- 💡 **사용 예시**: 잠재적인 공격 시도나 데이터 유출을 빠르게 탐지해 대응할 수 있어요.

## 9. Lambda

- ⚡ **서버리스 컴퓨팅**: 서버를 관리할 필요 없이 코드를 실행할 수 있어요.
- ⏳ **이벤트 기반**: 특정 이벤트가 발생할 때만 실행되므로 비용 절감에 탁월합니다.
- 💡 **사용 예시**: 파일 업로드 시 자동으로 이미지 리사이징, 실시간 데이터 처리 등 자동화 작업에 적합.

---

**💡 요약:**

- **EC2**: 확장 가능한 가상 서버.
- **S3**: 안전하고 저렴한 클라우드 스토리지.
- **IAM**: 세밀한 접근 권한 관리.
- **EKS**: Kubernetes 관리형 서비스.
- **LB**: 트래픽을 분산시켜 서버 부담 줄이기.
- **RDS**: 자동 관리형 데이터베이스.
- **CloudTrail**: 모든 활동을 기록해 보안 관리 강화.
- **GuardDuty**: AWS 인프라의 실시간 위협 탐지.
- **Lambda**: 서버리스 컴퓨팅으로 이벤트 기반 자동화.

AWS의 다양한 서비스를 통해 더 나은 클라우드 경험을 시작해보세요! 여러분의 선택은?👇
---

## 실무 적용 및 아키텍처 보강 가이드

### 3-Tier 웹 아키텍처에서의 서비스 결합 패턴

외부 트래픽은 ALB(ELB)를 거쳐 프라이빗 서브넷의 EC2 또는 EKS 파드로 전달되고, 정적 파일은 S3에, 트랜잭션 데이터는 Multi-AZ RDS에 저장하는 표준 다중 계층 구조를 구성합니다.

### IAM·CloudTrail·GuardDuty 3중 보안 방어선

IAM으로 사전 예방적 최소 권한을 강제하고, CloudTrail로 모든 API 변경 이력을 불변 저장하며, GuardDuty로 VPC Flow Logs·DNS·CloudTrail 이벤트를 실시간 상관 분석해 침해 징후를 탐지합니다.

### EC2·EKS·Lambda 컴퓨팅 모델 선택 기준

상시 가동 레거시 워크로드는 EC2, 마이크로서비스 기반 대규모 컨테이너 환경은 EKS, 간헐적 이벤트 처리 및 보안 자동화 작업은 Lambda를 선택하여 비용과 운영 효율을 극대화합니다.

### S3 및 RDS 데이터 보호와 KMS 암호화

S3 버킷과 RDS 인스턴스 생성 시 AWS KMS 기반 저장 데이터 암호화(SSE-KMS)를 기본 활성화하고, S3 버킷 버전 관리 및 RDS 자동 스냅샷 보존 주기를 설정합니다.

### 운영 점검 및 검증 매트릭스

| 점검 단계 | 검증 대상 | 권장 검증 방법 | 목표 상태 |
| :--- | :--- | :--- | :--- |
| **1단계: 컴퓨팅 & 컨테이너 계층** | 핵심 설정 및 정책 정합성 | `컴퓨팅 & 컨테이너 계층` 설정 감사 및 자동화 스캔 | EC2 가상 서버, EKS 관리형 쿠버네티스, Lambda 서버리스 기반 유연한 워크로드 실행 |
| **2단계: 스토리지 & 데이터베이스 계층** | 핵심 설정 및 정책 정합성 | `스토리지 & 데이터베이스 계층` 설정 감사 및 자동화 스캔 | S3 객체 스토리지(11 Nines 내구성)와 RDS 관리형 관계형 DB를 통한 데이터 영속성 확보 |
| **3단계: 보안·감사·위협 탐지 계층** | 핵심 설정 및 정책 정합성 | `보안·감사·위협 탐지 계층` 설정 감사 및 자동화 스캔 | IAM 최소 권한 제어, CloudTrail API 감사 로깅, GuardDuty 지능형 위협 탐지 통합 |

## 실무 적용 체크리스트

- [ ] AWS 계정 내 모든 리전에서 CloudTrail 다중 리전 로깅과 GuardDuty 위협 탐지가 활성화되어 있는지 확인한다
- [ ] S3 계정 수준 퍼블릭 액세스 차단(Block Public Access)과 기본 KMS 암호화가 적용되어 있는지 점검한다
- [ ] EC2 및 EKS 워커 노드가 프라이빗 서브넷에 배치되고 ALB를 통해서만 외부 트래픽을 수신하는지 검증한다
- [ ] RDS 인스턴스의 퍼블릭 액세스(Publicly Accessible) 옵션이 비활성화되어 있고 Multi-AZ가 적용되었는지 확인한다
- [ ] IAM 루트 계정에 MFA를 적용하고 모든 워크로드(EC2, EKS, Lambda)가 정적 키 대신 IAM Role을 사용하는지 점검한다

### 연관 기술 가이드

- [클라우드 보안 8기 2주차: AWS 보안 아키텍처 핵심 VPC부터 GuardDuty까지]({% post_url 2025-12-05-Cloud_Security_8Batch_2Week_AWS_Security_Architecture_Core_VPCFrom_GuardDutyTo_Complete_Conquer %})
- [AWS 클라우드 보안 완벽 가이드: IAM부터 EKS까지 보안 아키텍처]({% post_url 2026-01-14-AWS_Cloud_Security_Complete_Guide_IAMFrom_EKSTo_Security_Architecture %})
