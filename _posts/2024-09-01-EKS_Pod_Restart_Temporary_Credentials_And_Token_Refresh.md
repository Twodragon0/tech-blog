---
layout: post
title: "파드 재시작 시의 임시 자격 증명과 토큰 갱신"
date: 2024-09-01 20:36:28 +0900
last_modified_at: 2024-09-02T09:18:44+09:00
categories: [kubernetes, security]
tags: [EKS, IRSA, STS, IAM]
excerpt: "앞서 설명한 내용에서는 IRSA를 통해 파드가 AWS 리소스에 접근할 수 있는 임시 자격 증명을 어떻게 획득하고, 토큰이 만료되기 전에 어떻게 로테이션되는지를 설명했습니다. 이제, 파드가 재시작될 때 발생할 수 있는 상황과 이와 관련된 토큰 갱신 과정을 살펴보겠습니다."
description: "앞서 설명한 내용에서는 IRSA를 통해 파드가 AWS 리소스에 접근할 수 있는 임시 자격 증명을 어떻게 획득하고, 토큰이 만료되기 전에 어떻게 로테이션되는지를 설명했습니다. 이제, 파드가 재시작될 때 발생할 수 있는 상황과 이와 관련된 토큰 갱신 과정을 살펴보겠습니다."
keywords: [EKS, IRSA, STS, IAM]
author: Twodragon
comments: true
image: /assets/images/2024-09-01-EKS_Pod_Restart_Temporary_Credentials_And_Token_Refresh.jpg
image_alt: "EKS Pod Restart Temporary Credentials and Token Refresh"
toc: true
original_url: https://2twodragon.com/pod-restart-temp-auth-iam-role/
summary_card:
  title: "파드 재시작 시의 임시 자격 증명과 토큰 갱신"
  period: "2024-09-01"
  audience: "쿠버네티스 플랫폼 엔지니어, SRE, 클라우드 보안 아키텍트"
  categories:
    - { class: "kubernetes", label: "쿠버네티스" }
    - { class: "security", label: "보안" }
  tags:
    - "EKS"
    - "IRSA"
    - "STS"
    - "IAM"
  highlights:
    - { source: "파드 재시작 시 자격 증명 무효화", title: "기존 파드 볼륨의 임시 토큰을 폐기하고 신규 파드 생성 시 새 STS 세션 발급" }
    - { source: "kubelet 및 OIDC 토큰 주입 흐름", title: "ServiceAccount 검증 후 Projected Volume 경로에 신규 WebIdentity 토큰 마운트" }
    - { source: "고가용성 환경의 토큰 캐싱·초기화 설계", title: "초기화 지연 완화 및 만료 토큰 재사용 방지를 위한 SDK 클라이언트 갱신 전략" }
---

{% include ai-summary-card.html %}

> 이 글은 2twodragon.com(워드프레스)에서 2024-09-01에 처음 게시된 글을 옮긴 것입니다.

<!-- wp-post-upgraded:v1 -->
## Executive Summary

> **경영진 브리핑**: Amazon EKS 환경에서 파드 재시작(롤링 업데이트, 장애 복구, 오토스케일링) 시 IRSA 임시 자격 증명이 재발급·주입되는 내부 라이프사이클과 고가용성 애플리케이션을 위한 토큰 갱신·캐싱 설계 원칙을 분석합니다.

### 위험 스코어카드

| 주요 위협 및 취약점 | 위험도 | 비즈니스 영향 | 핵심 완화 조치 |
| :--- | :---: | :--- | :--- |
| **애플리케이션 시작 시 만료·무효 토큰 캐싱** | High | 재시작 또는 토큰 로테이션 이후 AWS API 호출이 ExpiredTokenException으로 실패 | Default Credential Provider Chain의 파일 리로드 활성화 |
| **대규모 파드 동시 재시작 시 STS Throttling** | Medium | 노드 드레인·배포 시 단시간 대량 AssumeRoleWithWebIdentity 호출로 지연 발생 | 리전별 STS 엔드포인트 사용 및 순차 롤링 배포 설정 |
| **침해된 파드 세션 토큰의 잔여 유효시간 악용** | Medium | 파드 강제 재시작 후에도 기존 발급된 STS 자격 증명이 만료 전까지 외부에서 악용 가능 | IAM Role MaxSessionDuration 축소 및 인라인 Deny 정책 즉시 적용 |

### 핵심 아키텍처 및 보안 비교

| 영역 / 구분 | 세부 구성 및 특징 | 아키텍처·보안 영향 | 실무 권장 기준 |
| :--- | :--- | :--- | :--- |
| **정상 실행 중 로테이션** | kubelet이 만료 시간(expirationSeconds)의 80% 시점에 토큰 파일 자동 갱신 | 파드 재시작 없이 SDK가 다음 API 호출 시 새 토큰 로드 | 무중단 자격 증명 갱신 |
| **파드 재시작(Pod Restart)** | 기존 파드 종료와 함께 Projected Volume 폐기 후 새 파드에 신규 토큰 발급 | 새로운 STS 세션 ID로 AssumeRoleWithWebIdentity 재호출 | 초기화 시점에 완전한 신규 세션 확보 |
| **자격 증명 침해 대응** | 파드 재배포 + IAM Role에 조건부 DateLessThan Deny 정책 추가 | 기존 발급된 STS 임시 토큰까지 즉시 무효화 | 침해 세션의 잔여 유효시간 악용 완벽 차단 |

앞서 설명한 내용에서는 IRSA를 통해 파드가 AWS 리소스에 접근할 수 있는 임시 자격 증명을 어떻게 획득하고, 토큰이 만료되기 전에 어떻게 로테이션되는지를 설명했습니다. 이제, 파드가 재시작될 때 발생할 수 있는 상황과 이와 관련된 토큰 갱신 과정을 살펴보겠습니다.

### 파드 재시작 시의 상황

Kubernetes 환경에서 파드는 다양한 이유로 재시작될 수 있습니다. 예를 들어, 애플리케이션 업데이트, 장애 복구, 노드의 스케일링 또는 수동 재배포 등이 원인이 될 수 있습니다. 파드가 재시작되면 기존의 임시 자격 증명은 더 이상 유효하지 않으며, 새로운 자격 증명이 필요합니다.

### 파드 재시작 시 임시 자격 증명 획득 과정

1.  **새로운 파드 생성:** 파드가 재시작되면 Kubernetes는 새로운 파드를 생성합니다. 이 과정에서 파드에 할당된 서비스 어카운트와 연결된 IAM 역할이 확인됩니다.
2.  **임시 자격 증명 요청:** 새로 생성된 파드는 kubelet을 통해 AWS IAM 역할과 연계된 새로운 임시 자격 증명을 요청합니다. 이 자격 증명은 새롭게 부여되며, 이전에 사용된 자격 증명은 더 이상 사용할 수 없습니다.
3.  **자격 증명의 주입:** 새로운 임시 자격 증명은 파드 내의 특정 경로에 주입됩니다. 파드는 이 자격 증명을 사용하여 AWS 리소스에 접근할 수 있게 됩니다.

### 파드 재시작과 토큰 갱신의 중요성

파드가 재시작되면 새롭게 발급된 임시 자격 증명을 통해 AWS 리소스에 접근할 수 있기 때문에, 파드의 재시작은 자격 증명의 안전성을 보장하는 데 중요한 역할을 합니다. 즉, 임시 자격 증명이 유효하지 않거나 손상된 경우, 파드를 재시작함으로써 새로운 자격 증명을 확보할 수 있습니다.

### 실무에서의 고려사항

파드가 재시작될 때마다 새로운 임시 자격 증명을 얻어야 한다는 점은 클라우드 인프라의 안정성과 보안을 높이는 데 기여하지만, 동시에 다음과 같은 사항들을 고려해야 합니다:

- **파드 초기화 시간:** 파드가 재시작되면서 새로운 자격 증명을 얻는 과정에서 약간의 지연이 발생할 수 있습니다. 이는 특히 높은 가용성을 요구하는 서비스에서 중요한 요소입니다.
- **애플리케이션의 유연성:** 애플리케이션이 새로운 자격 증명을 즉시 인식하고 사용할 수 있도록 구현되어야 합니다. 이는 재시작 시 자격 증명 로딩이 정상적으로 이루어지도록 설계되어야 합니다.
- **토큰 만료 처리:** 파드가 만료된 토큰을 사용하는 상황을 방지하기 위해, 애플리케이션은 주기적으로 토큰을 로드하고 이를 캐싱할 수 있는 메커니즘을 가져야 합니다.

## 파드 재시작 시 임시 자격 증명 갱신 알고리즘

아래는 파드 재시작 시 임시 자격 증명 갱신 과정을 표현한 흐름도입니다:

```mermaid
flowchart TD
    A["1. 파드 재시작 발생"] --> B["2. 새로운 파드 생성 및 ServiceAccount 확인"]
    B --> C["3. kubelet이 OIDC Projected Token 발급 요청"]
    C --> D["4. AWS STS AssumeRoleWithWebIdentity 호출"]
    D --> E["5. 신규 임시 자격 증명 발급 및 파드 볼륨 주입"]
    E --> F["6. 파드가 갱신된 자격 증명으로 AWS 리소스 접근"]
```

## 참고 자료

파드 재시작 시 임시 자격 증명 갱신과 관련된 더욱 자세한 내용은 아래 링크에서 확인할 수 있습니다:

- [Kubernetes에서 파드 라이프사이클 관리](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/)
- [AWS와 Kubernetes 통합: IAM Roles for Service Accounts](https://docs.aws.amazon.com/eks/latest/userguide/iam-roles-for-service-accounts.html)
- [Kubernetes에서의 서비스 어카운트 설정](https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/)

## 결론

파드 재시작 시 임시 자격 증명의 갱신과 새로운 자격 증명의 획득은 Kubernetes와 AWS 통합 환경에서 중요한 관리 요소입니다. 이를 통해 파드가 항상 유효한 자격 증명을 통해 안전하게 AWS 리소스에 접근할 수 있도록 보장할 수 있습니다. 실무에서는 이러한 과정이 원활하게 이루어지도록 파드 재시작 정책과 애플리케이션의 토큰 관리 방식을 신중하게 고려해야 합니다.

이러한 이해를 통해, 보다 안전하고 안정적인 클라우드 환경을 구축할 수 있을 것입니다.

## Renewal of Temporary Credentials and Token Rotation upon Pod Restart

In the previous sections, we discussed how IRSA enables a pod to access AWS resources by acquiring temporary credentials, and how token rotation occurs before expiration. Now, let’s delve into what happens when a pod restarts and how the related token renewal process is managed.

### Scenario: Pod Restart

In a Kubernetes environment, pods can restart for various reasons, such as application updates, failure recovery, node scaling, or manual redeployment. When a pod restarts, the existing temporary credentials are no longer valid, and new credentials need to be obtained.

### Process of Acquiring Temporary Credentials upon Pod Restart

1.  **Creation of a New Pod:** When a pod restarts, Kubernetes creates a new pod. During this process, the service account assigned to the pod and the associated IAM role are verified.
2.  **Request for Temporary Credentials:** The newly created pod requests new temporary credentials through the kubelet, which are linked to the associated AWS IAM role. The previous credentials are no longer usable.
3.  **Injection of Credentials:** The new temporary credentials are injected into the pod at a specific path, allowing the pod to access AWS resources securely.

### Importance of Token Renewal and Pod Restart

When a pod restarts, it receives newly issued temporary credentials, ensuring continued secure access to AWS resources. Restarting the pod plays a critical role in maintaining the security of the credentials. If the temporary credentials are no longer valid or have been compromised, restarting the pod ensures that new credentials are acquired.

### Considerations in Practice

While acquiring new temporary credentials upon each pod restart enhances cloud infrastructure security and stability, there are several practical considerations:

- **Pod Initialization Time:** There may be a slight delay when obtaining new credentials during pod initialization, which is especially important for services requiring high availability.
- **Application Flexibility:** The application should be designed to immediately recognize and use the new credentials. Properly handling credential loading during restarts is crucial.
- **Handling Token Expiration:** To prevent the pod from using expired tokens, the application should periodically reload tokens and implement a caching mechanism.

## Algorithm for Temporary Credentials Renewal upon Pod Restart

Below is a concise step-by-step sequence representing the process of renewing temporary credentials upon pod restart:

```text
[1. Pod Restarts] -> [2. New Pod Created] -> [3. Verify ServiceAccount & IAM Role]
  -> [4. Kubelet Requests Projected Token & STS Temporary Credentials]
  -> [5. New Temporary Credentials Injected into Pod Volume]
  -> [6. Pod Accesses AWS Resources with Fresh Credentials]
```

## References

For more detailed information on the renewal of temporary credentials upon pod restart, refer to the following links:

- [Managing Pod Lifecycle in Kubernetes](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/)
- [Integrating AWS and Kubernetes: IAM Roles for Service Accounts](https://docs.aws.amazon.com/eks/latest/userguide/iam-roles-for-service-accounts.html)
- [Configuring Service Accounts in Kubernetes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/)

## Conclusion

Renewing temporary credentials and acquiring new credentials upon pod restart are critical management aspects in a Kubernetes and AWS integrated environment. This process ensures that pods can always access AWS resources securely with valid credentials. In practice, careful consideration of pod restart policies and application token management is essential for smooth operations.

With this understanding, you can build a more secure and stable cloud environment.
---

## 실무 적용 및 아키텍처 보강 가이드

### 리전별 STS 엔드포인트(Regional STS) 활성화

파드 기동 초기 지연(Cold Start)과 글로벌 STS 엔드포인트 병목을 줄이기 위해 `AWS_STS_REGIONAL_ENDPOINTS=regional` 환경 변수를 기본 활성화합니다.

### Projected ServiceAccount 토큰 유효 기간 튜닝

ServiceAccount 어노테이션(`eks.amazonaws.com/token-expiration`)을 워크로드 위험도에 맞춰 3600초(1시간)~86400초(24시간) 사이로 조정하여 보안성과 STS 호출 빈도의 균형을 맞춥니다.

### 파드 강제 재시작 시 기존 STS 세션 즉시 무효화(Revocation)

파드 재시작만으로는 이미 외부로 유출된 STS 임시 자격 증명이 만료 시각까지 유효할 수 있으므로, 사고 발생 시 IAM Role의 `AWSRevokeOlderSessions` 인라인 정책을 함께 적용합니다.

### 운영 점검 및 검증 매트릭스

| 점검 단계 | 검증 대상 | 권장 검증 방법 | 목표 상태 |
| :--- | :--- | :--- | :--- |
| **1단계: 파드 재시작 시 자격 증명 무효화** | 핵심 설정 및 정책 정합성 | `파드 재시작 시 자격 증명 무효화` 설정 감사 및 자동화 스캔 | 기존 파드 볼륨의 임시 토큰을 폐기하고 신규 파드 생성 시 새 STS 세션 발급 |
| **2단계: kubelet 및 OIDC 토큰 주입 흐름** | 핵심 설정 및 정책 정합성 | `kubelet 및 OIDC 토큰 주입 흐름` 설정 감사 및 자동화 스캔 | ServiceAccount 검증 후 Projected Volume 경로에 신규 WebIdentity 토큰 마운트 |
| **3단계: 고가용성 환경의 토큰 캐싱·초기화 설계** | 핵심 설정 및 정책 정합성 | `고가용성 환경의 토큰 캐싱·초기화 설계` 설정 감사 및 자동화 스캔 | 초기화 지연 완화 및 만료 토큰 재사용 방지를 위한 SDK 클라이언트 갱신 전략 |

## 실무 적용 체크리스트

- [ ] 파드 내 AWS_STS_REGIONAL_ENDPOINTS=regional 설정이 활성화되어 초기 STS 호출 지연이 최소화되어 있는지 확인한다
- [ ] 애플리케이션 코드가 AWS 자격 증명을 전역 변수에 영구 고정하지 않고 SDK 기본 Credential Provider를 통해 주기적으로 갱신하는지 점검한다
- [ ] ServiceAccount의 eks.amazonaws.com/token-expiration 설정값이 조직의 최소 권한 세션 만료 정책과 일치하는지 확인한다
- [ ] 대규모 롤링 업데이트 시 STS API Rate Limit을 피하도록 Deployment의 maxSurge 및 maxUnavailable 값을 검증한다
- [ ] 자격 증명 유출 사고 시 파드 재시작과 동시에 기존 STS 세션을 즉시 차단하는 IAM Revoke 절차서를 구비한다

### 연관 기술 가이드

- [AWS IAM과 IRSA 이해하기]({% post_url 2024-08-30-AWS_IAM_And_IRSA_Basics %})
- [AWS 클라우드 보안 완벽 가이드: IAM부터 EKS까지 보안 아키텍처]({% post_url 2026-01-14-AWS_Cloud_Security_Complete_Guide_IAMFrom_EKSTo_Security_Architecture %})
