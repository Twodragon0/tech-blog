---
layout: post
title: "AWS Site-to-Site VPN 기반의 EKS 클러스터 접근을 위한 최종 아키텍처 구성도"
date: 2025-03-31 14:55:07 +0900
last_modified_at: 2025-04-04T10:45:39+09:00
categories: [cloud, kubernetes]
tags: [AWS, Site-to-Site-VPN, EKS, Networking]
excerpt: "아래는 사내 Wi-Fi 사용자가 AWS 클라우드의 EKS 내부 서비스(ClusterIP)에 안전하게 접근 할 수 있도록 구축하는 상세한 통합 가이드입니다."
description: "아래는 사내 Wi-Fi 사용자가 AWS 클라우드의 EKS 내부 서비스(ClusterIP)에 안전하게 접근 할 수 있도록 구축하는 상세한 통합 가이드입니다."
keywords: [AWS, Site-to-Site-VPN, EKS, Networking]
author: Twodragon
comments: true
image: /assets/images/2025-03-31-AWS_Site-to-Site_VPN_EKS_Cluster_Access_Architecture.png
image_alt: "AWS Site-to-Site VPN EKS Cluster Access Architecture"
toc: true
original_url: https://2twodragon.com/aws-vpn-eks/
summary_card:
  title: "AWS Site-to-Site VPN 기반의 EKS 클러스터 접근을 위한 최종 아키텍처 구성도"
  period: "2025-03-31"
  audience: "클라우드 네트워크 아키텍트, EKS 플랫폼 엔지니어, 하이브리드 보안 담당자"
  categories:
    - { class: "cloud", label: "클라우드" }
    - { class: "kubernetes", label: "쿠버네티스" }
  tags:
    - "AWS"
    - "Site-to-Site-VPN"
    - "EKS"
    - "Networking"
  highlights:
    - { source: "IKEv2 기반 Site-to-Site VPN 및 Transit Gateway 허브", title: "온프레미스 방화벽(Palo Alto)과 AWS TGW 간 이중화 IPsec 터널 구성 및 정적·동적 라우팅 설계" }
    - { source: "Route 53 Resolver Inbound Endpoint 하이브리드 DNS", title: "전용 Resolver VPC를 통해 온프레미스 DNS에서 AWS 프라이빗 호스트 존 도메인 완벽 질의" }
    - { source: "Private EKS 및 Internal ALB 보안 접근 통제", title: "퍼블릭 노출 없이 온프레미스 Wi-Fi/사내망 대역에서만 Internal ALB 및 EKS 워크로드에 접근" }
---

{% include ai-summary-card.html %}

> 이 글은 2twodragon.com(워드프레스)에서 2025-03-31에 처음 게시된 글을 옮긴 것입니다.

<!-- wp-post-upgraded:v1 -->
## Executive Summary

> **경영진 브리핑**: 온프레미스 사내망(Palo Alto 방화벽 및 내부 DNS)과 AWS 클라우드를 Site-to-Site VPN(IKEv2) 및 Transit Gateway로 연결하고, Route 53 Resolver Inbound Endpoint와 Internal ALB를 통해 프라이빗 Amazon EKS 클러스터에 안전하게 접근하는 엔터프라이즈 하이브리드 아키텍처를 상세히 다룹니다.

### 위험 스코어카드

| 주요 위협 및 취약점 | 위험도 | 비즈니스 영향 | 핵심 완화 조치 |
| :--- | :---: | :--- | :--- |
| **단일 VPN 터널만 활성화하여 유지보수 시 하이브리드 연결 단절** | High | AWS VPN 엔드포인트 정기 유지보수 시 단일 터널 끊김으로 사내망의 EKS 접근 전면 중단 | AWS Site-to-Site VPN의 2개 터널(Tunnel 1 & 2) 모두 활성화 및 DPD/헬스체크 구성 |
| **VPN 터널에 레거시 IKEv1 및 약한 암호화 알고리즘(SHA1/3DES) 허용** | Medium | 암호학적 취약점으로 인한 IPsec 터널 트래픽 복호화 및 컴플라이언스 위반 | IKEv2 전용 강제 및 AES-256-GCM, SHA-256 이상, DH Group 14+ 적용 |
| **Internal ALB Security Group에 온프레미스 전체 대역 과다 개방** | Medium | 온프레미스 감염 단말이 VPN을 타고 EKS 내부 서비스의 비인가 포트에 접근 | Internal ALB SG에서 허용된 사내 서브넷 CIDR과 HTTPS(443) 포트만 최소 허용 |

### 핵심 아키텍처 및 보안 비교

| 영역 / 구분 | 세부 구성 및 특징 | 아키텍처·보안 영향 | 실무 권장 기준 |
| :--- | :--- | :--- | :--- |
| **하이브리드 연결 계층** | Palo Alto Firewall ↔ AWS Site-to-Site VPN ↔ Transit Gateway | 온프레미스(10.0.0.0/8)와 다중 AWS VPC 간 암호화된 IPsec 터널 및 중앙 라우팅 | IKEv2, 이중 터널 활성화, TGW Route Table 분리 |
| **하이브리드 DNS 계층** | On-prem CoreDNS ↔ Route 53 Resolver Inbound Endpoint (192.168.100.0/24) | 사내망에서 AWS Private Hosted Zone 도메인(`*.internal.example.com`)을 프라이빗 IP로 해석 | UDP/TCP 53번 포트만 온프레미스 DNS IP에 한해 허용 |
| **워크로드·인그레스 계층** | Internal ALB ↔ Amazon EKS Cluster (192.168.0.0/16) | 퍼블릭 인터넷 노출 없이 사내 인가 사용자에게만 마이크로서비스 엔드포인트 제공 | aws-load-balancer-scheme: internal 및 ACM TLS 적용 |

아래는 **사내 Wi-Fi 사용자가 AWS 클라우드의 EKS 내부 서비스(ClusterIP)에 안전하게 접근**할 수 있도록 구축하는 상세한 통합 가이드입니다.

![AWS Site-to-Site VPN EKS Cluster Access Architecture image 1](/assets/images/2025-03-31-AWS_Site-to-Site_VPN_EKS_Cluster_Access_Architecture.png)

---

## 1. 최종 아키텍처 구성도 (상세)

![AWS Site-to-Site VPN EKS Cluster Access Architecture image 2](/assets/images/wp/aws-vpn-eks/aws-vpn-eks-2.png)

---

## 2. 구성 요소 상세 설명

| **서비스/구성요소** | **설명 및 역할** |
|----|----|
| **사내 Wi-Fi 사용자** | AWS 내 프라이빗 EKS 서비스에 접근을 요청하는 사용자 |
| **사내 DNS 서버** | AWS Private DNS(eks.internal) 요청을 받아 Resolver로 전달하는 역할 |
| **Palo Alto Firewall** | 온프레미스 보안 담당, AWS와의 VPN 터널(Static,IKEv2) 연결 및 관리 |
| **AWS Site-to-Site VPN** | Palo Alto Firewall과 AWS 간의 보안 터널 (Static Routing, IKEv2) |
| **AWS Transit Gateway (TGW)** | VPN과 VPC(Resolver,EKS)를 연결하여 네트워크를 중앙에서 관리 |
| **Route53 Resolver** | 온프레미스의 DNS 요청을 AWS 내부 DNS로 전달 및 응답처리 |
| **Route53 Private Hosted Zone** | AWS 내부 서비스 도메인(eks.internal)을 관리하는 프라이빗 DNS 영역 |
| **EKS 클러스터 (ClusterIP 서비스)** | Kubernetes 기반 컨테이너 워크로드 관리, 프라이빗 IP를 가진 내부 서비스 |

---

## 3. 단계별 상세 구축 방법

## ① AWS Site-to-Site VPN (Static Routing, IKEv2)

- AWS VPN 생성 시 **Static Routing** 및 **IKEv2** 선택 필수
- Palo Alto Firewall에 다음과 같이 정적 경로 추가 예시:

```text
set network virtual-router default routing-table ip static-route AWS_VPC destination 192.168.0.0/16 interface tunnel.x
```

## ② AWS Transit Gateway (TGW)

## Attachments 설정 (예시)

| **리소스**              | **CIDR**         | **Attachment ID 예시**       |
|-------------------------|------------------|------------------------------|
| VPN Attachment          | 10.100.0.0/16    | tgw-attach-0123456789abcdef0 |
| EKS VPC Attachment      | 192.168.0.0/16   | tgw-attach-abcdef01234567890 |
| Resolver VPC Attachment | 192.168.100.0/24 | tgw-attach-fedcba9876543210  |

## TGW Route Table 수동 구성 예시

| **Destination CIDR** | **Target Attachment** |
|----|----|
| 10.100.0.0/16 (온프레미스) | VPN Attachment (tgw-attach-0123456789abcdef0) |
| 192.168.0.0/16 (EKS VPC) | EKS VPC Attachment (tgw-attach-abcdef01234567890) |
| 192.168.100.0/24 (Resolver VPC) | Resolver Attachment (tgw-attach-fedcba9876543210) |

- Association: EKS VPC, Resolver VPC 필수
- Propagation: 사용하지 않음 (Static Routing이므로)

## ③ EKS VPC Route Table 구성

| **Destination CIDR (사내 CIDR)** | **Target (TGW)**           |
|----------------------------------|----------------------------|
| 10.100.0.0/16                    | Transit Gateway (tgw-xxxx) |

## ④ Route53 Resolver 설정 (필수)

- **Inbound Endpoint** 구성:
- 서브넷 최소 2개 IP (예: 10.0.10.10, 10.0.11.10)
- Security Group에서 DNS(UDP/TCP 53) 허용 (사내 CIDR)
- **Resolver 서브넷 Route Table 필수**:

```yaml
Destination: 10.100.0.0/16 (사내 CIDR)
Target: Transit Gateway (tgw-xxxx)
```

## ⑤ 사내 DNS 서버 Forwarding 구성

- 사내 DNS 서버에서 조건부 전달자로 AWS Resolver IP 설정 (BIND 예시):

```text
zone "eks.internal" {
    type forward;
    forwarders { 10.0.10.10; 10.0.11.10; };
};
```

## ⑥ Route53 Private Hosted Zone

- 프라이빗 도메인 생성 및 EKS ClusterIP 서비스 연결:

```text
myservice.eks.internal → [ClusterIP 주소]
```

## ⑦ EKS 노드 Security Group 설정

| **Type**    | **Protocol** | **Port(s)** | **Source**       | **설명**               |
|-------------|--------------|-------------|------------------|------------------------|
| Custom TCP  | TCP          | 80,443 등   | 10.100.0.0/16    | 온프레미스 접근 허용   |
| Custom UDP  | UDP          | 53(옵션)    | 10.100.0.0/16    | DNS 질의 허용(옵션)    |
| All traffic | All          | All         | Node SG 자체     | 노드 간 내부 통신 허용 |
| HTTPS       | TCP          | 443         | Control Plane SG | EKS API 통신 필수 허용 |

---

## 최종 체크리스트

- \[✅\] AWS VPN Static 라우팅 (IKEv2)
- \[✅\] TGW Attachments 및 Routes 설정
- \[✅\] EKS VPC Route Table 설정
- \[✅\] Route53 Resolver Endpoint 구성
- \[✅\] Resolver VPC Route Table 설정
- \[✅\] 사내 DNS Forwarding 설정
- \[✅\] Route53 Private Hosted Zone 설정
- \[✅\] EKS ClusterIP 서비스 DNS 설정
- \[✅\] EKS 노드 Security Group 구성
- \[✅\] Palo Alto Firewall Static Routing 추가

---

## 최종 연결 테스트 방법

```text
# DNS 테스트
dig myservice.eks.internal

# 통신 테스트
ping [EKS_Service_IP]
telnet [EKS_Service_IP] [Port]
```

---

## 구성의 핵심 이점 요약

- VPN 및 프라이빗 DNS 기반으로 외부 노출 최소화
- TGW 중앙 관리로 네트워크 운영 간소화
- 내부 DNS(eks.internal)를 통해 편리한 서비스 접근
- Kubernetes 서비스 안전한 내부 IP 사용 (ClusterIP)

---

## 왜 다른 CIDR 간 통신이 가능한가?

- TGW는 서로 다른 CIDR을 가진 네트워크를 연결하고, 라우팅 테이블을 이용해 패킷을 정확한 목적지로 전달합니다.
- VPN 터널은 중간 네트워크(169.254.x.x)를 이용하여 양측의 네트워크를 연결하며, 라우팅 테이블의 정보로 정확히 패킷을 전달합니다.
- 서로의 라우팅 테이블만 정확히 설정되면, **다른 CIDR의 네트워크 간에도 문제없이 통신 가능**합니다.
---

## 실무 적용 및 아키텍처 보강 가이드

### Transit Gateway(TGW)를 통한 EKS VPC와 Resolver VPC 통합 라우팅

Site-to-Site VPN을 개별 VPC의 VGW에 직접 붙이는 대신 Transit Gateway에 연결하면, 향후 신규 워크로드 VPC가 추가되더라도 단일 VPN 터널과 중앙 Resolver VPC(Route 53 Inbound Endpoint)를 모든 VPC가 그대로 공유할 수 있습니다.

### Route 53 Resolver Inbound Endpoint와 조건부 포워딩(Conditional Forwarding)

온프레미스 DNS(CoreDNS/BIND)에 사내 AWS 전용 도메인(예: `eks.internal.corp`)에 대한 조건부 포워딩 규칙을 설정하여 Resolver VPC의 Inbound Endpoint ENI IP 2개(Multi-AZ)로 질의를 전달하면, 사내 사용자가 Internal ALB의 프라이빗 도메인으로 즉시 접속할 수 있습니다.

### Internal ALB Security Group 및 EKS 서브넷 양방향 라우팅 검증

온프레미스 패킷이 Internal ALB에 도달하더라도 EKS VPC 서브넷 라우팅 테이블에 온프레미스 대역(`10.0.0.0/8` → `tgw-xxx`) 복귀 경로(Return Route)가 누락되면 비대칭 라우팅이나 타임아웃이 발생하므로 양방향 라우팅 테이블을 반드시 함께 검증합니다.

### 코드형 아키텍처 다이어그램(Diagrams as Code)과의 연계

본 하이브리드 VPN·TGW·EKS 토폴로지는 Python `diagrams` 라이브러리를 통해 코드로 버전 관리할 수 있으며, 네트워크 대역이나 서브넷 변경 시 Git PR을 통해 아키텍처 구성도를 자동 갱신합니다.

### 운영 점검 및 검증 매트릭스

| 점검 단계 | 검증 대상 | 권장 검증 방법 | 목표 상태 |
| :--- | :--- | :--- | :--- |
| **1단계: IKEv2 기반 Site-to-Site VPN 및 Transit Gateway 허브** | 핵심 설정 및 정책 정합성 | `IKEv2 기반 Site-to-Site VPN 및 Transit Gateway 허브` 설정 감사 및 자동화 스캔 | 온프레미스 방화벽(Palo Alto)과 AWS TGW 간 이중화 IPsec 터널 구성 및 정적·동적 라우팅 설계 |
| **2단계: Route 53 Resolver Inbound Endpoint 하이브리드 DNS** | 핵심 설정 및 정책 정합성 | `Route 53 Resolver Inbound Endpoint 하이브리드 DNS` 설정 감사 및 자동화 스캔 | 전용 Resolver VPC를 통해 온프레미스 DNS에서 AWS 프라이빗 호스트 존 도메인 완벽 질의 |
| **3단계: Private EKS 및 Internal ALB 보안 접근 통제** | 핵심 설정 및 정책 정합성 | `Private EKS 및 Internal ALB 보안 접근 통제` 설정 감사 및 자동화 스캔 | 퍼블릭 노출 없이 온프레미스 Wi-Fi/사내망 대역에서만 Internal ALB 및 EKS 워크로드에 접근 |

## 실무 적용 체크리스트

- [ ] AWS Site-to-Site VPN 구성 시 IKEv2와 강력한 암호화 스위트(AES-256, SHA-256, DH Group 14 이상)를 강제하고 2개의 터널을 모두 UP 상태로 유지한다
- [ ] EKS VPC와 Resolver VPC의 서브넷 라우팅 테이블에 온프레미스 CIDR 대역이 Transit Gateway(tgw-xxx)를 향하도록 양방향 경로가 등록되어 있는지 확인한다
- [ ] Route 53 Resolver Inbound Endpoint를 최소 2개 이상의 가용 영역(Multi-AZ)에 배치하고 Security Group에서 온프레미스 DNS 서버 IP의 53번 포트(TCP/UDP)만 허용한다
- [ ] EKS Ingress의 ALB가 internet-facing이 아닌 internal 스킴으로 생성되었는지 확인하고 Security Group 인바운드를 온프레미스 사용자 대역의 443 포트로 제한한다
- [ ] CloudWatch VPN TunnelState 메트릭과 TGW 패킷 드롭 지표를 모니터링하여 터널 다운 시 즉시 알림이 발생하도록 경보를 설정한다

### 연관 기술 가이드

- [코드로 그리는 클라우드 아키텍처: Diagrams 활용 가이드]({% post_url 2025-04-04-Diagrams_as_Code_Cloud_Architecture_Guide %})
- [AWS 클라우드 보안 완벽 가이드: IAM부터 EKS까지 보안 아키텍처]({% post_url 2026-01-14-AWS_Cloud_Security_Complete_Guide_IAMFrom_EKSTo_Security_Architecture %})
