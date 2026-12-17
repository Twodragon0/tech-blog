---
layout: post
title: "AWS 클라우드 보안 체크리스트 & ISMS-P 컴플라이언스 가이드"
date: 2024-11-02 06:33:00 +0900
last_modified_at: 2024-11-02T08:42:44+09:00
categories: [security, cloud]
tags: [AWS, ISMS-P, Compliance, Checklist]
excerpt: "AWS 클라우드에서 보안은 선택이 아닌 필수입니다! 데이터를 안전하게 보호하고, 컴플라이언스까지 충족하기 위해 알아야 할 주요 보안 가이드를 소개합니다. 이 체크리스트로 계정 관리부터 네트워크, 데이터 보안까지 모든 항목을 한번에 확인해보세요."
description: "AWS 클라우드에서 보안은 선택이 아닌 필수입니다! 데이터를 안전하게 보호하고, 컴플라이언스까지 충족하기 위해 알아야 할 주요 보안 가이드를 소개합니다. 이 체크리스트로 계정 관리부터 네트워크, 데이터 보안까지 모든 항목을 한번에 확인해보세요."
keywords: [AWS, ISMS-P, Compliance, Checklist]
author: Twodragon
comments: true
image: /assets/images/2024-11-02-AWS_Cloud_Security_Checklist_And_ISMS-P_Compliance_Guide.jpg
image_alt: "AWS Cloud Security Checklist and ISMS-P Compliance"
toc: true
original_url: https://2twodragon.com/aws-isms-p/
redirect_from:
  - /posts/2024/11/02/AWS_Cloud_Security_Checklist_And_ISMS-P_Compliance_Guide/
summary_card:
  title: "AWS 클라우드 보안 체크리스트 & ISMS-P 컴플라이언스 가이드"
  period: "2024-11-02"
  audience: "정보보호 담당자, ISMS-P 인증 심사 준비 조직, 클라우드 보안 엔지니어"
  categories:
    - { class: "security", label: "보안" }
    - { class: "cloud", label: "클라우드" }
  tags:
    - "AWS"
    - "ISMS-P"
    - "Compliance"
    - "Checklist"
  highlights:
    - { source: "계정·권한 및 접근 통제 (ISMS-P 2.5~2.6)", title: "IAM 역할 기반 최소 권한, 전 계정 MFA 강제, 원격 접근 및 특수 권한 통제" }
    - { source: "네트워크 및 암호화 보호 대책 (ISMS-P 2.6~2.7)", title: "VPC·Security Group·NACL·WAF 계층 방어 및 KMS 기반 저장·전송 데이터 암호화" }
    - { source: "로깅·모니터링 및 개인정보 생명주기 (ISMS-P 2.9~3.4)", title: "CloudTrail·CloudWatch 장기 보관 및 S3·RDS 내 개인정보 암호화·안전 파기" }
---

{% include ai-summary-card.html %}

> 이 글은 2twodragon.com(워드프레스)에서 2024-11-02에 처음 게시된 글을 옮긴 것입니다.

<!-- wp-post-upgraded:v1 -->
## Executive Summary

> **경영진 브리핑**: 국내 ISMS-P(정보보호 및 개인정보보호 관리체계) 인증 심사 기준(2.5 인증 및 권한관리 ~ 3.4 개인정보 암호화·파기)을 AWS 클라우드 네이티브 보안 서비스(IAM, KMS, VPC, WAF, CloudTrail, GuardDuty)에 매핑하여 실무 점검 항목으로 정리합니다.

### 위험 스코어카드

| 주요 위협 및 취약점 | 위험도 | 비즈니스 영향 | 핵심 완화 조치 |
| :--- | :---: | :--- | :--- |
| **장기 미사용 IAM 계정 및 MFA 미적용 방치** | High | ISMS-P 2.5.1/2.5.4 결함 판정 및 유출된 자격 증명을 통한 무단 콘솔 접근 | IAM Credential Report 정기 감사 및 MFA 강제 정책 적용 |
| **KMS 암호키 회전(Key Rotation) 및 접근 로그 누락** | High | ISMS-P 2.7.2 암호키 관리 결함 및 개인정보 평문 저장으로 인한 법적 제재 | KMS 자동 키 회전 활성화 및 S3·EBS·RDS 기본 암호화 적용 |
| **CloudTrail 접속 기록 보관 기간(1년/2년) 미달** | Medium | ISMS-P 2.9.4 로그 및 접속기록 관리 기준 미충족 및 침해 사고 포렌식 불가 | S3 Object Lock 및 Lifecycle 정책으로 법정 보존 기간 강제 |

### 핵심 아키텍처 및 보안 비교

| 영역 / 구분 | 세부 구성 및 특징 | 아키텍처·보안 영향 | 실무 권장 기준 |
| :--- | :--- | :--- | :--- |
| **2.5 인증 및 권한관리** | 2.5.1 사용자 계정 관리, 2.5.4 비밀번호·MFA, 2.5.5 특수 권한 | AWS IAM, IAM Identity Center, IAM Access Analyzer | 루트·IAM 전원 MFA, 90일 미사용 키 비활성화 |
| **2.6 접근통제** | 2.6.1 네트워크 접근, 2.6.2 정보시스템 접근, 2.6.6 원격접근 | VPC, Security Group, NACL, AWS WAF, SSM Session Manager | 0.0.0.0/0 관리 포트 차단, VPN/SSM 경유 접속 |
| **2.7 암호화 적용** | 2.7.1 암호정책 적용, 2.7.2 암호키 관리 | AWS KMS, ACM(Certificate Manager), S3/RDS/EBS 암호화 | 연 1회 KMS 자동 키 회전, TLS 1.2+ 전송 구간 암호화 |
| **2.9 / 2.11 로깅·모니터링** | 2.9.4 로그 및 접속기록 관리, 2.11.3 이상행위 모니터링 | AWS CloudTrail, CloudWatch Logs, Amazon GuardDuty | 접속기록 1년 이상 위변조 방지 보관, 실시간 경보 연동 |
| **3.2 ~ 3.4 개인정보 보호** | 3.2 수집·이용, 3.3 파기, 3.4 개인정보 암호화 | Amazon Macie, S3 Lifecycle, RDS 암호화 | 보유기간 경과 개인정보 영구 삭제 및 컬럼·볼륨 암호화 |

AWS 클라우드에서 보안은 선택이 아닌 필수입니다! 데이터를 안전하게 보호하고, 컴플라이언스까지 충족하기 위해 알아야 할 주요 보안 가이드를 소개합니다. 이 체크리스트로 계정 관리부터 네트워크, 데이터 보안까지 모든 항목을 한번에 확인해보세요.

---

## 1. 계정 관리 & 권한 통제: IAM으로 강화된 보안!

- **ISMS-P 항목**: 사용자 계정 관리(2.5.1), MFA 설정, 비밀번호 정책 적용(2.5.4)
- IAM으로 사용자별 역할(Role)과 권한을 설정하고 불필요한 계정을 제거해 접근을 최소화하세요.
- Multi-Factor Authentication(MFA)로 보안 레벨을 높이고, 강력한 비밀번호 정책으로 계정을 보호하세요.

## 2. 접근 제어: 최소 권한 부여로 보안 강화

- **ISMS-P 항목**: 특수 계정 및 권한 관리(2.5.5), 정보 시스템 접근(2.6.2), 원격 접근 통제(2.6.6)
- AWS 권한 관리 도구로 관리자 권한을 최소화하고, 서비스별 접근을 세부 조정하여 필요한 서비스에만 접근할 수 있도록 제한하세요.

## 3. 네트워크 보안: 보안 그룹과 NACL로 외부 위협 방어

- **ISMS-P 항목**: 네트워크 접근(2.6.1), 보안 관제(2.10.2), 인터넷 통제(2.6.7)
- AWS 보안 그룹과 VPC, NACL 설정을 통해 네트워크 접근을 철저히 통제하세요. AWS Network Firewall과 WAF로 DDoS와 같은 외부 위협으로부터 보호할 수 있습니다.

## 4. 데이터 보안 및 암호화: 데이터는 소중히 보호하기

- **ISMS-P 항목**: 암호키 관리(2.7.2), 정보 전송 보안(2.10.5)
- KMS(Key Management Service)로 암호키를 안전하게 관리하고, S3, EBS, RDS 등의 데이터를 암호화하세요. CloudTrail을 통해 암호화된 데이터에 대한 접근 기록을 로깅하여 보안을 강화할 수 있습니다.

## 5. 로깅 및 모니터링: 실시간 이상 탐지 및 대응 가능

- **ISMS-P 항목**: 로그 및 접속기록 관리(2.9.4), 이상행위 모니터링(2.11.3)
- CloudTrail과 CloudWatch로 인스턴스와 네트워크의 접근 기록을 모니터링하며 이상 행위 발생 시 빠르게 탐지할 수 있습니다. 로그 데이터는 장기 보관하여 행위 추적성도 확보하세요.

## 6. 개인정보 보호: 안전한 개인정보 관리 체계

- **ISMS-P 항목**: 개인정보 수집 및 이용 관리(3.2), 개인정보 파기(3.3), 암호화(3.4)
- S3와 RDS에서 개인정보를 암호화하고 접근을 통제하세요. 사용하지 않는 개인정보는 파기 정책에 따라 안전하게 삭제하고, 필요한 경우 영구 삭제할 수 있도록 설정합니다.

---

💡 **Tip**: AWS의 GuardDuty, Inspector, Detective와 같은 보안 서비스로 위협을 자동으로 탐지하고, ISMS-P 컴플라이언스를 효과적으로 유지하세요. 지속적인 보안 관리로 AWS 환경의 안전을 강화하세요!
---

## 실무 적용 및 아키텍처 보강 가이드

### ISMS-P 2.5 인증 및 권한관리 증적 자동화

AWS IAM Credential Report와 IAM Access Analyzer를 월 1회 정기 실행하여 퇴사자·장기 미사용 계정 삭제 이력과 MFA 100% 적용 증적을 자동 수집합니다.

### ISMS-P 2.6 원격 접근 통제 및 망분리 구현

퍼블릭 인터넷에서 SSH(22)·RDP(3389)·DB 포트로의 직접 접근을 Security Group에서 전면 차단하고, AWS Client VPN 또는 Systems Manager Session Manager를 통한 MFA 인증 접속만 허용합니다.

### ISMS-P 2.7 KMS 암호키 생명주기 관리

고객 관리형 키(CMK)에 대해 연 1회 자동 키 회전(`EnableKeyRotation`)을 활성화하고, KMS Key Policy에서 키 관리자(Key Admin)와 키 사용자(Key User) 역할을 분리합니다.

### ISMS-P 2.9.4 로그 위변조 방지 및 법정 보관 기간 준수

CloudTrail 로그가 저장되는 전용 S3 버킷에 파일 무결성 검증(Log File Validation)과 S3 Object Lock(Compliance 모드)을 설정하고 Lifecycle 정책으로 최소 1년(개인정보처리시스템 2년) 이상 보관합니다.

### 운영 점검 및 검증 매트릭스

| 점검 단계 | 검증 대상 | 권장 검증 방법 | 목표 상태 |
| :--- | :--- | :--- | :--- |
| **1단계: 계정·권한 및 접근 통제 (ISMS-P 2.5~2.6)** | 핵심 설정 및 정책 정합성 | `계정·권한 및 접근 통제 (ISMS-P 2.5~2.6)` 설정 감사 및 자동화 스캔 | IAM 역할 기반 최소 권한, 전 계정 MFA 강제, 원격 접근 및 특수 권한 통제 |
| **2단계: 네트워크 및 암호화 보호 대책 (ISMS-P 2.6~2.7)** | 핵심 설정 및 정책 정합성 | `네트워크 및 암호화 보호 대책 (ISMS-P 2.6~2.7)` 설정 감사 및 자동화 스캔 | VPC·Security Group·NACL·WAF 계층 방어 및 KMS 기반 저장·전송 데이터 암호화 |
| **3단계: 로깅·모니터링 및 개인정보 생명주기 (ISMS-P 2.9~3.4)** | 핵심 설정 및 정책 정합성 | `로깅·모니터링 및 개인정보 생명주기 (ISMS-P 2.9~3.4)` 설정 감사 및 자동화 스캔 | CloudTrail·CloudWatch 장기 보관 및 S3·RDS 내 개인정보 암호화·안전 파기 |

## 실무 적용 체크리스트

- [ ] ISMS-P 2.5 항목 준수를 위해 모든 IAM 주체의 MFA 활성화 여부와 90일 이상 미사용 Access Key 존재 여부를 월간 점검한다
- [ ] ISMS-P 2.6 항목에 따라 프로덕션 Security Group 내 0.0.0.0/0 인바운드 허용 규칙(특히 22, 3389, 3306, 5432 포트)을 전수 제거한다
- [ ] ISMS-P 2.7 항목을 충족하도록 S3, EBS, RDS의 KMS 암호화 적용 상태와 KMS CMK 연간 자동 회전 설정을 확인한다
- [ ] ISMS-P 2.9.4 기준에 맞춰 CloudTrail 로그 무결성 검증 활성화 및 법정 의무 보관 기간(1~2년) S3 수명주기 정책을 검증한다
- [ ] AWS Security Hub의 CIS AWS Foundations Benchmark 및 ISMS-P 매핑 규칙을 활성화하여 상시 컴플라이언스 점수를 모니터링한다

### 연관 기술 가이드

- [2025 ISMS-P 인증 완벽 가이드: AWS 환경에서 관리체계 수립 및 보호대책 구현]({% post_url 2026-01-14-2025_ISMS-P_Certification_Complete_Guide_AWS_In_Environment_Management_System_Establishment_And_Protection_Measures_Implementation %})
- [클라우드 보안 8기 4주차: 통합 보안 취약점 점검 및 ISMS-P 인증 대응]({% post_url 2025-12-19-Cloud_Security_8Batch_4Week_Integration_Security_Vulnerability_Inspection_And_ISMS-P_Certification_Response %})
