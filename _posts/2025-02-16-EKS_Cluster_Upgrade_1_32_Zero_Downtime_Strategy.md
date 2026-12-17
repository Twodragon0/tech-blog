---
layout: post
title: "EKS Cluster 업그레이드와 무중단 배포를 위한 고려사항 및 전략"
date: 2025-02-16 23:43:48 +0900
last_modified_at: 2025-02-26T13:44:59+09:00
categories: [kubernetes, devops]
tags: [EKS, Kubernetes, Upgrade, Zero-Downtime]
excerpt: "EKS Cluster의 버전 업그레이드 과정은 단순히 최신 기능 도입을 넘어서, 클러스터 보안 강화, 애플리케이션 가용성 유지, 그리고 다양한 인프라 구성 요소의 변경 사항을 종합적으로 고려해야 하는 작업입니다."
description: "EKS Cluster의 버전 업그레이드 과정은 단순히 최신 기능 도입을 넘어서, 클러스터 보안 강화, 애플리케이션 가용성 유지, 그리고 다양한 인프라 구성 요소의 변경 사항을 종합적으로 고려해야 하는 작업입니다."
keywords: [EKS, Kubernetes, Upgrade, Zero-Downtime]
author: Twodragon
comments: true
image: /assets/images/2025-02-16-EKS_Cluster_Upgrade_1_32_Zero_Downtime_Strategy.jpg
image_alt: "EKS Cluster Upgrade 1.32 Zero Downtime Strategy"
toc: true
original_url: https://2twodragon.com/eks-cluster-upgrade-1-32/
summary_card:
  title: "EKS Cluster 업그레이드와 무중단 배포를 위한 고려사항 및 전략"
  period: "2025-02-16"
  audience: "쿠버네티스 플랫폼 엔지니어, DevOps/SRE 팀, 클라우드 아키텍트"
  categories:
    - { class: "kubernetes", label: "쿠버네티스" }
    - { class: "devops", label: "DevOps" }
  tags:
    - "EKS"
    - "Kubernetes"
    - "Upgrade"
    - "Zero-Downtime"
  highlights:
    - { source: "PDB(PodDisruptionBudget) 및 노드 드레인 설계", title: "disruptionsAllowed 계산식 검증으로 단일 파드 무한 대기 방지 및 최소 가용성 보장" }
    - { source: "4대 무중단 배포(Zero-Downtime) 전략", title: "롤링 업데이트·Readiness Probe·Blue-Green·Canary·임시 Replica 증설 조합" }
    - { source: "IMDSv2 단계적 전환 및 호환성 검증", title: "SSRF 방어를 위한 세션 토큰 기반 IMDSv2 선택적 검증 후 강제화(Required) 전환" }
---

{% include ai-summary-card.html %}

> 이 글은 2twodragon.com(워드프레스)에서 2025-02-16에 처음 게시된 글을 옮긴 것입니다.

<!-- wp-post-upgraded:v1 -->
## Executive Summary

> **경영진 브리핑**: Amazon EKS 클러스터 버전 업그레이드(예: 1.29 → 1.32) 시 서비스 중단을 원천 방지하기 위한 PodDisruptionBudget(PDB) 설계, 노드 드레인 절차, Blue-Green/Canary 무중단 배포 전략, 그리고 보안 강화를 위한 IMDSv2 단계적 전환 가이드를 정리합니다.

### 위험 스코어카드

| 주요 위협 및 취약점 | 위험도 | 비즈니스 영향 | 핵심 완화 조치 |
| :--- | :---: | :--- | :--- |
| **단일 레플리카(replicas: 1) 워크로드에 minAvailable: 1 PDB 설정** | High | disruptionsAllowed가 0이 되어 kubectl drain 및 관리형 노드그룹 업그레이드가 무한 대기 후 실패 | 최소 replicas 2 이상 확보 또는 maxUnavailable: 1 / 백분율 PDB 적용 |
| **사전 호환성 검증 없는 IMDSv2 즉시 강제(HttpTokens=required)** | High | 구버전 AWS SDK를 사용하는 파드나 데몬셋이 메타데이터 토큰 발급에 실패해 인증 장애 발생 | CloudWatch MetadataNoToken 메트릭이 0임을 확인한 후 강제 모드로 전환 |
| **제거된(Deprecated) Kubernetes API 리소스 미점검** | High | EKS 컨트롤 플레인 업그레이드 후 구버전 API 매니페스트 배포 실패 및 애드온 오작동 | kubent( Kube No Trouble) 및 EKS Cluster Insights로 사전 스캔 |

### 핵심 아키텍처 및 보안 비교

| 영역 / 구분 | 세부 구성 및 특징 | 아키텍처·보안 영향 | 실무 권장 기준 |
| :--- | :--- | :--- | :--- |
| **Rolling Update (롤링 업데이트)** | 기존 파드를 순차적으로 새 파드로 교체 (Readiness Probe 필수) | 추가 인프라 비용이 낮고 Kubernetes 기본 Deployment로 즉시 구현 | PDB와 연동하여 드레인 중에도 최소 가용 파드 수 유지 |
| **Blue-Green 배포 (노드그룹/환경)** | 신규 버전 노드그룹(Green)을 병렬 생성 후 워크로드 이관 및 구 노드그룹(Blue) 제거 | 노드 AMI·IMDSv2·커널 변경 시 가장 안전한 롤백 보장 | EKS 워커 노드 업그레이드 시 표준 권장 방식 |
| **Canary 배포 (카나리)** | 일부 트래픽(예: 5~10%)만 신규 버전에 먼저 라우팅하여 메트릭 검증 후 점진 확대 | 실제 프로덕션 트래픽에서 에러율·지연시간 이상 징후 조기 차단 | ALB Ingress 가중치 또는 Argo Rollouts/Service Mesh 활용 |
| **IMDSv2 전환 (Optional → Required)** | 세션 ориенти드 PUT 토큰 방식으로 SSRF 기반 자격 증명 탈취 차단 | MetadataNoToken 메트릭 모니터링을 통한 무중단 보안 하드닝 | Launch Template의 HttpTokens 및 HopLimit 단계적 적용 |

EKS Cluster의 버전 업그레이드 과정은 단순히 최신 기능 도입을 넘어서, 클러스터 보안 강화, 애플리케이션 가용성 유지, 그리고 다양한 인프라 구성 요소의 변경 사항을 종합적으로 고려해야 하는 작업입니다. 이번 포스트에서는 EKS Cluster 업그레이드 시 고려해야 할 주요 요소와 무중단 배포(Zero-downtime Deployment)를 위한 전략, 그리고 최근 이슈로 떠오른 IMDSv2 전환 관련 내용을 자세히 살펴봅니다.

## 1. EKS Cluster 업그레이드 고려사항

### 1.1. 사전 준비 및 백업

- 릴리즈 노트 및 문서 확인: 새 버전(예: 1.29 → 1.32)에서 변경된 내용과 호환성 이슈를 미리 파악합니다.
- 백업 및 롤백 계획: 클러스터 구성, 애플리케이션 설정, 데이터베이스 등 주요 요소의 백업을 진행하고, 문제가 발생할 경우 신속히 롤백할 수 있도록 대비합니다.

### 1.2. 노드 드레인(Node Drain)과 PDB(Pod Disruption Budget) 설정

업그레이드 시 노드 유지보수나 교체를 위해 kubectl drain 명령을 사용하면, 해당 노드의 모든 pod를 다른 노드로 재배치하게 됩니다. 이 과정에서 PodDisruptionBudget(PDB) 설정은 애플리케이션 가용성을 유지하는 데 중요한 역할을 합니다.

- PDB의 역할: PDB는 애플리케이션이 항상 일정 수 이상의 pod를 유지하도록 보장하여, 업그레이드 또는 유지보수 중에 발생할 수 있는 서비스 중단을 예방합니다. 예를 들어:

`apiVersion: policy/v1 kind: PodDisruptionBudget spec: minAvailable: 1 selector: matchLabels: app: your-app`

위와 같이 설정된 경우, pod 수가 1개라면 Allowed Disruptions가 0이 되어 pod eviction(축출)이 차단되므로, 노드 드레인 작업이 무한 대기 상태에 빠질 수 있습니다.

- Allowed Disruptions 계산: Kubernetes는 아래와 같이 계산합니다.

`disruptionsAllowed := currentHealthy - desiredHealthy if expectedCount <= 0 || disruptionsAllowed <= 0 { disruptionsAllowed = 0 }`

- currentHealthy: 현재 Ready 상태의 pod 수
- desiredHealthy: PDB 스펙에 따라 유지되어야 하는 최소 pod 수 (예, minAvailable 또는 maxUnavailable에 의해 결정)

자세한 계산 방식은 [Kubernetes 공식 문서의 PDB Calculation](https://kubernetes.io/docs/tasks/run-application/configure-pdb/#pdb-calculation)을 참고하세요.

![EKS Cluster Upgrade 1.32 Zero Downtime Strategy image 2](/assets/images/wp/eks-cluster-upgrade-1-32/eks-cluster-upgrade-1-32-2.png)

### 1.3. 단계적 업그레이드 및 노드 드레인

- 순차적 진행: 한 번에 모든 노드를 drain하지 않고, 각 노드별로 새 pod가 다른 노드에 재배치되고 Ready 상태로 전환된 후 기존 pod를 종료하는 방식으로 진행합니다.
- 임시 PDB 조정: 긴급 상황에는 maxUnavailable 값을 백분율(예: maxUnavailable: 25%)로 조정하거나 임시로 증가시켜, 노드 드레인 작업이 원활하게 진행되도록 할 수 있습니다.

## 2. 무중단 배포(Zero-downtime Deployment) 전략

업그레이드와 유지보수 중에도 애플리케이션의 연속성을 보장하기 위해 무중단 배포 전략을 사용하는 것이 중요합니다.

### 2.1. 롤링 업데이트 (Rolling Updates)

- 점진적 교체: 기존 pod를 순차적으로 대체하여, 항상 일정 수의 pod가 서비스 중임을 보장합니다.
- Readiness/Liveness Probe 사용: 새 pod가 완전히 준비되었는지 확인한 후 트래픽을 전달함으로써, 미완료 상태의 pod로 인한 장애를 방지합니다.

### 2.2. Blue-Green Deployment

- 두 환경 병행 운영: 현재 운영 중인 Blue 환경과 새 버전의 Green 환경을 동시에 구성한 후, Green 환경이 준비되면 트래픽을 전환합니다.
- 빠른 롤백: 문제가 발생할 경우 Blue 환경으로 즉시 복귀할 수 있어 다운타임을 최소화할 수 있습니다.

### 2.3. Canary Deployment

- 부분적 배포: 새 버전을 일부 pod나 특정 사용자 그룹에 먼저 배포하여 모니터링한 후, 이상이 없을 경우 전체 배포를 진행합니다.
- 모니터링 및 리소스 관리: 새로운 버전의 성능과 안정성을 면밀히 모니터링하며, 문제가 감지되면 즉시 대응할 수 있습니다.

### 2.4. 임시 Replica 증가

- 서비스 연속성 확보: 업그레이드 전 임시로 replica 수를 늘려, pod eviction 등 작업 중에도 서비스 중단을 방지합니다.
- 작업 완료 후 복구: 업그레이드 완료 후 정상 replica 수로 되돌려 리소스 최적화를 진행합니다.

![EKS Cluster Upgrade 1.32 Zero Downtime Strategy image 3](/assets/images/wp/eks-cluster-upgrade-1-32/eks-cluster-upgrade-1-32-3.png)

## 3. 추가 고려사항: IMDSv2 전환 전략

AWS에서는 보안 강화 목적으로 Instance Metadata Service Version 2(IMDSv2) 사용을 권장하고 있으며, EKS 업그레이드 시에도 이 설정이 중요한 고려 요소로 부각되고 있습니다.

### 3.1. IMDSv2란?

- 보안 강화: IMDSv2는 기존 IMDSv1보다 세션 토큰 기반 인증 방식을 사용하여, SSRF(Server-Side Request Forgery) 등 보안 취약점을 줄여줍니다.
- AWS 권장 사항: 최신 보안 모범 사례에 따라, AWS는 IMDSv2를 기본적으로 사용하도록 권장하고 있습니다.

### 3.2. 강제화 vs. 선택적 적용

- 강제화 적용:
- 장점: 보안성이 크게 향상되어 인스턴스 메타데이터 접근 시 인증이 강화됩니다.
- 주의사항: 기존 레거시 애플리케이션이나 AMI가 IMDSv2를 지원하지 않을 경우, 호환성 문제가 발생할 수 있으므로 사전 테스트가 필수적입니다.
- 선택적 적용:
- 유연성: 호환성 문제로 인해 IMDSv2를 즉시 강제화하지 않고, 선택적으로 적용할 수 있습니다.
- 점진적 전환: 테스트 및 검증을 거쳐, 안정성이 확보된 후 강제화로 전환하는 단계적 전략을 사용할 수 있습니다.

### 3.3. 적용 방법

- EC2 인스턴스 설정: IMDSv2는 EC2 인스턴스의 launch template 또는 CloudFormation 템플릿에서 메타데이터 옵션을 통해 설정할 수 있습니다.
- 검증 및 테스트: 클러스터 업그레이드 전, 별도의 테스트 환경에서 IMDSv2 전환 효과와 애플리케이션 호환성을 충분히 검증합니다.
- 업그레이드 전략에 통합: 클러스터 업그레이드 작업 시 IMDSv2 적용 여부를 명확히 결정하고, 선택적 적용을 통해 문제 발생 시 빠른 대응이 가능하도록 준비합니다.

## 4. 통합 전략: EKS 업그레이드 및 무중단 배포 실행 단계

업그레이드와 무중단 배포를 동시에 달성하기 위한 단계별 전략은 다음과 같습니다.

## 1. 사전 준비: 릴리즈 노트 확인, 백업, 롤백 계획 수립, 현재 PDB 및 IMDSv2 설정 상태 점검 및 필요시 임시 조정

## 2. 업그레이드 전 트래픽 분산 및 Replica 증가: 무중단 배포를 위해 replica 수를 임시로 증가시키고, Canary 또는 Blue-Green 전략을 통해 새 버전의 안정성을 검증

## 3. 노드 드레인 및 업그레이드 진행: 노드를 순차적으로 drain하면서, 각 노드의 pod가 다른 노드에 안전하게 재배치되는지 확인. IMDSv2 적용 여부도 함께 검증하며, 호환성 문제 발생 시 선택적 적용 전략을 활용

## 4. 모니터링 및 검증: 업그레이드 전 과정에서 애플리케이션 상태, PDB Allowed Disruptions, IMDSv2 호환성, 노드 상태 등을 면밀히 모니터링

## 5. 후처리 및 복구: 업그레이드 완료 후 임시로 증가시킨 replica 수와 PDB 설정, 그리고 IMDSv2 설정(선택적 적용 → 강제화 전환 등)을 최종 점검 및 복구

## 5. 결론

EKS Cluster 업그레이드는 클러스터 구성 요소, 애플리케이션 가용성, 보안 강화 등 다양한 측면을 종합적으로 고려해야 하는 작업입니다.

- 노드 드레인 및 PDB 설정은 업그레이드 시 애플리케이션의 최소 가용성을 보장하는 핵심 요소이며, 무중단 배포 전략(롤링 업데이트, Blue-Green, Canary, 임시 Replica 증가 등)을 통해 사용자에게 서비스 중단 없이 새로운 버전을 제공할 수 있습니다.
- 또한, IMDSv2 전환은 최신 보안 모범 사례를 적용하는 중요한 변화로, 강제화와 선택적 적용 전략을 상황에 맞게 검토하여 점진적으로 도입하는 것이 바람직합니다.

이와 같이 여러 요소를 통합한 전략을 수립하면, 최신 기능 도입과 함께 보안, 가용성, 호환성을 모두 만족하는 안정적인 EKS Cluster 운영이 가능합니다.

참고 자료

- [Kubernetes 공식 문서: Configure Pod Disruption Budgets](https://kubernetes.io/docs/tasks/run-application/configure-pdb/#pdb-calculation)
- [DevOps Log – EKS 업그레이드 사례](https://devops-log.meiko.co.kr/eks-1)
- [AWS 공식 문서 – Instance Metadata Service Version 2](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/configuring-instance-metadata-service.html)

이 글이 EKS Cluster 업그레이드와 무중단 배포, 그리고 IMDSv2 전환 전략에 대한 이해에 도움이 되길 바랍니다. 질문이나 추가 의견이 있으시면 댓글로 남겨주세요!
---

## 실무 적용 및 아키텍처 보강 가이드

### EKS Cluster Insights 및 Deprecated API 사전 점검

컨트롤 플레인을 1.32로 업그레이드하기 전 AWS 콘솔의 EKS Cluster Insights와 `kubent`를 실행하여 제거된 API 버전과 CoreDNS·kube-proxy·VPC CNI 애드온의 버전 호환성 매트릭스를 먼저 검증합니다.

### PDB(PodDisruptionBudget) 교착 상태(Deadlock) 예방

`minAvailable: 100%` 또는 `replicas: 1`에서의 `minAvailable: 1`은 Eviction API를 영구 차단하므로, 모든 프로덕션 Deployment는 `replicas >= 2`와 `maxUnavailable: 25%`(또는 `1`) 조합으로 표준화합니다.

### CloudWatch MetadataNoToken 기반 IMDSv2 무중단 전환

신규 노드그룹에서 IMDSv2를 `required`로 전환하기 전, 기존 노드들의 EC2 CloudWatch 메트릭인 `MetadataNoToken` 호출 건수를 최소 1~2주간 모니터링하여 IMDSv1을 호출하는 레거시 SDK나 에이전트를 모두 식별·업데이트합니다.

### Karpenter 또는 Managed Node Group을 활용한 노드 교체

인플레이스(In-place) 노드 업그레이드 대신 신규 EKS Optimized AMI가 적용된 새 노드그룹(또는 Karpenter NodePool)을 프로비저닝하고 `cordon` 및 순차 `drain`으로 파드를 안전하게 이주시킵니다.

### 운영 점검 및 검증 매트릭스

| 점검 단계 | 검증 대상 | 권장 검증 방법 | 목표 상태 |
| :--- | :--- | :--- | :--- |
| **1단계: PDB(PodDisruptionBudget) 및 노드 드레인 설계** | 핵심 설정 및 정책 정합성 | `PDB(PodDisruptionBudget) 및 노드 드레인 설계` 설정 감사 및 자동화 스캔 | disruptionsAllowed 계산식 검증으로 단일 파드 무한 대기 방지 및 최소 가용성 보장 |
| **2단계: 4대 무중단 배포(Zero-Downtime) 전략** | 핵심 설정 및 정책 정합성 | `4대 무중단 배포(Zero-Downtime) 전략` 설정 감사 및 자동화 스캔 | 롤링 업데이트·Readiness Probe·Blue-Green·Canary·임시 Replica 증설 조합 |
| **3단계: IMDSv2 단계적 전환 및 호환성 검증** | 핵심 설정 및 정책 정합성 | `IMDSv2 단계적 전환 및 호환성 검증` 설정 감사 및 자동화 스캔 | SSRF 방어를 위한 세션 토큰 기반 IMDSv2 선택적 검증 후 강제화(Required) 전환 |

## 실무 적용 체크리스트

- [ ] EKS 업그레이드 전 Cluster Insights와 kubent를 실행해 대상 버전(1.32)에서 제거된 Kubernetes API 사용 여부를 전수 확인한다
- [ ] 모든 워크로드의 PodDisruptionBudget(PDB)에서 disruptionsAllowed가 0이 되어 노드 드레인을 차단하는 항목이 없는지 점검한다
- [ ] 핵심 서비스의 replica 수를 최소 2개 이상으로 유지하고 Readiness Probe와 topologySpreadConstraints가 설정되어 있는지 확인한다
- [ ] EC2 CloudWatch의 MetadataNoToken 메트릭이 0임을 검증한 뒤 노드 Launch Template의 IMDSv2를 required로 전환한다
- [ ] 컨트롤 플레인 업그레이드 직후 VPC CNI, CoreDNS, kube-proxy, EBS CSI Driver 애드온을 호환 버전으로 순차 업데이트한다

### 연관 기술 가이드

- [Karpenter v1.5.3 노드 통합으로 인한 대규모 장애 분석 및 해결]({% post_url 2025-10-02-Karpenter_v153_Node_Integration_Due_to_Large_scale_Incident_Analysis_And_Resolution %})
- [클라우드 보안 8기 7주차: Docker & Kubernetes 보안 실전 가이드]({% post_url 2026-01-15-Cloud_Security_Course_8Batch_7Week_Docker_Kubernetes_Security_Practical_Guide %})
