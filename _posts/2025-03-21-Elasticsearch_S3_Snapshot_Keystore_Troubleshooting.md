---
layout: post
title: "Elasticsearch S3 스냅샷 문제 해결하기: Keystore 정리와 노드 간 통신 점검"
date: 2025-03-21 16:44:45 +0900
last_modified_at: 2025-03-21T16:44:49+09:00
categories: [devops, cloud]
tags: [Elasticsearch, S3, Snapshot, Keystore]
excerpt: "최근 Elasticsearch 클러스터에서 S3 스냅샷 저장소를 사용할 때 “The AWS Access Key Id you provided does not exist in our records”라는 오류가 발생했습니다."
description: "최근 Elasticsearch 클러스터에서 S3 스냅샷 저장소를 사용할 때 “The AWS Access Key Id you provided does not exist in our records”라는 오류가 발생했습니다."
keywords: [Elasticsearch, S3, Snapshot, Keystore]
author: Twodragon
comments: true
image: /assets/images/2025-03-21-Elasticsearch_S3_Snapshot_Keystore_Troubleshooting.png
image_alt: "Elasticsearch S3 Snapshot Keystore Troubleshooting"
toc: true
original_url: https://2twodragon.com/elasticsearch-s3-keystore/
summary_card:
  title: "Elasticsearch S3 스냅샷 문제 해결하기: Keystore 정리와 노드 간 통신 점검"
  period: "2025-03-21"
  audience: "데이터 플랫폼 엔지니어, SRE, 클라우드 인프라 운영자"
  categories:
    - { class: "devops", label: "DevOps" }
    - { class: "cloud", label: "클라우드" }
  tags:
    - "Elasticsearch"
    - "S3"
    - "Snapshot"
    - "Keystore"
  highlights:
    - { source: "Elasticsearch S3 스냅샷 인증 실패 원인 분석", title: "전체 마스터·데이터 노드 간 elasticsearch.keystore 설정 불일치 및 캐시된 구 자격 증명 문제" }
    - { source: "노드 간 네트워크(9200/9300) 및 S3 엔드포인트 점검", title: "클러스터 내부 Transport 통신(9300/TCP) 및 S3 VPC 엔드포인트 라우팅 무결성 검증" }
    - { source: "무중단 Keystore 정리 및 리포지토리 재등록 절차", title: "불필요 키 제거, reload_secure_settings API 호출, 스냅샷 리포지토리 재연결 실무 가이드" }
---

{% include ai-summary-card.html %}

> 이 글은 2twodragon.com(워드프레스)에서 2025-03-21에 처음 게시된 글을 옮긴 것입니다.

<!-- wp-post-upgraded:v1 -->
## Executive Summary

> **경영진 브리핑**: 자체 구축(Self-Managed) Elasticsearch 클러스터에서 Amazon S3 스냅샷 백업 구성 시 발생하는 자격 증명 캐싱 오류, 노드 간 `elasticsearch.keystore` 불일치, 그리고 네트워크 통신 문제를 진단하고 해결하는 실무 트러블슈팅 절차를 정리합니다.

### 위험 스코어카드

| 주요 위협 및 취약점 | 위험도 | 비즈니스 영향 | 핵심 완화 조치 |
| :--- | :---: | :--- | :--- |
| **일부 워커·데이터 노드의 elasticsearch.keystore 누락** | High | 샤드가 할당된 특정 노드가 S3에 접근하지 못해 스냅샷이 Partial 또는 Failed 상태로 실패 | Ansible/자동화 스크립트로 전 노드에 동일한 keystore 엔트리 동기화 |
| **elasticsearch.yml 설정 파일에 AWS Secret Key 평문 기재** | High | 버전8 이상에서 시작 오류 유발 및 설정 파일 유출 시 S3 백업 버킷 전체 탈취 위험 | 반드시 elasticsearch-keystore 명령어로 암호화 저장 또는 IAM Role 사용 |
| **스냅샷 실패 방치로 인한 재해 복구(DR) 시점 목표(RPO) 위반** | Medium | 인덱스 손상이나 랜섬웨어 침해 시 최신 백업이 없어 데이터 영구 유실 | SLM(Snapshot Lifecycle Management) 실패 알림 연동 및 정기 복구 테스트 |

### 핵심 아키텍처 및 보안 비교

| 영역 / 구분 | 세부 구성 및 특징 | 아키텍처·보안 영향 | 실무 권장 기준 |
| :--- | :--- | :--- | :--- |
| **노드 간 Keystore 불일치** | `repository_verification_exception: [s3_repo] a file written by master to the store cannot be accessed` | 마스터 노드는 S3 접근에 성공했으나 일부 데이터 노드에 `s3.client.default.*` 키가 누락됨 | 모든 노드의 `elasticsearch-keystore list` 대조 및 일괄 등록 |
| **캐시된 구 자격 증명 잔류** | Keystore에 새 AWS 키를 넣었음에도 이전 키의 `InvalidAccessKeyId` / `AccessDenied` 지속 발생 | 메모리 내 S3 클라이언트 인스턴스가 이전 키 또는 기존 Repository 메타데이터를 캐싱 | `POST _nodes/reload_secure_settings` 호출 또는 리포지토리 재등록·순차 재시작 |
| **네트워크 / S3 통신 차단** | `SdkClientException: Unable to execute HTTP request: Connect timed out` | 데이터 노드에서 S3 엔드포인트(443) 아웃바운드 차단 또는 노드 간 9300 포트 차단 | S3 Gateway VPC Endpoint 라우팅 및 9200/9300 Security Group 점검 |

최근 Elasticsearch 클러스터에서 S3 스냅샷 저장소를 사용할 때 “The AWS Access Key Id you provided does not exist in our records”라는 오류가 발생했습니다. 클러스터 내 일부 노드는 IAM Role을 통한 자격 증명이 제대로 작동하는 반면, 한두 노드에서는 잘못된 자격 증명이 전달되어 문제가 발생했습니다. 원인으로는 한 노드의 라우팅 테이블 차이와 함께 Elasticsearch keystore에 잘못된 AWS 키가 캐시된 경우가 의심되었습니다. 😱

이번 포스트에서는 문제 상황과 해결 과정을 단계별로 정리하고, keystore에서 잘못된 AWS 키를 제거하는 방법과 클러스터 내 각 노드 간 통신(Open Port) 확인 방법까지 자세하게 설명합니다. 🚀

![Elasticsearch S3 Snapshot Keystore Troubleshooting image 1](/assets/images/2025-03-21-Elasticsearch_S3_Snapshot_Keystore_Troubleshooting.png)

---

## 문제 상황 개요

- **오류 메시지:** S3 저장소를 사용해 스냅샷을 생성할 때 일부 노드에서 “InvalidAccessKeyId” 오류가 발생했습니다.

## 환경

- **클러스터 구성:** 3개의 노드로 구성
- **IAM Role:** 모든 노드에 IAM Role이 할당되어 S3Full 권한을 보유
- **설정:** Elasticsearch 설정 파일이나 환경 변수에 AWS Access Key와 Secret Key는 명시하지 않음
- **네트워크:** 한 노드만 라우팅 테이블이 다른 것으로 의심되어, 클러스터 내 노드 간 통신이나 S3 통신에 문제가 있을 수 있음

---

## 문제 해결 단계

## 1. 클러스터 노드 및 네트워크 환경 점검

- **노드 환경 확인:** 클러스터의 모든 노드가 동일하게 EC2 인스턴스에서 실행되고 있는지 확인합니다. 만약 일부 노드가 온프레미스나 EC2 외부에서 실행 중이라면, 인스턴스 프로파일을 통해 자격 증명을 획득할 수 없습니다.
- **라우팅 테이블 점검:** 한 노드의 라우팅 테이블이 다른 노드와 다르다면, 해당 노드가 외부 S3 엔드포인트(예: s3.ap-northeast-2.amazonaws.com)로 나가는 트래픽이나 클러스터 내 IP 통신에 문제가 생길 수 있습니다. AWS 보안 그룹 및 네트워크 ACL, 라우팅 테이블 설정을 재검토하여 모든 노드 간 통신이 원활한지 확인합니다.

---

## 2. Elasticsearch 설정 검토

- **IAM Role 사용 확인:** elasticsearch.yml 파일이나 JVM 옵션에서 AWS Access Key, Secret Key와 관련된 설정이 남아 있지 않은지 확인합니다. 올바른 설정은 EC2 인스턴스 메타데이터(169.254.169.254)를 통해 IAM Role 자격 증명을 가져오도록 구성하는 것입니다.
- **AWS 리전 설정 명시:** 클러스터 내 모든 노드가 동일한 AWS 리전을 사용하도록 아래와 같이 elasticsearch.yml 파일에 추가합니다.

```yaml
cloud.aws.region: "ap-northeast-2"
```

이 설정은 AWS SDK가 올바른 S3 엔드포인트를 선택하는 데 중요한 역할을 합니다.

---

## 3. 캐시된 자격 증명 문제 해결: Snapshot Repository 삭제 및 노드 재시작

이전에 생성된 snapshot repository가 잘못된 자격 증명을 캐싱하고 있을 가능성이 있습니다.

- **Snapshot Repository 삭제:** 모든 노드에서 아래 API를 사용해 저장소를 삭제합니다.

```text
DELETE /_snapshot/your_snapshot_repository
```

- **클러스터 전체 재시작:** 모든 노드를 재시작하여 캐시된 잘못된 자격 증명이 초기화되도록 합니다.

```bash
sudo systemctl restart elasticsearch
```

재시작 후 모든 노드가 정상적으로 클러스터에 조인되는지 Elasticsearch 로그를 확인합니다.

---

## 4. Repository 재생성 및 검증

- **Repository 재생성:** 재시작 후, IAM Role 기반으로 S3 스냅샷 저장소를 재생성합니다. AWS Access Key나 Secret Key를 명시하지 않습니다.

```text
PUT /_snapshot/your_snapshot_repository
{
  "type": "s3",
  "settings": {
    "bucket": "your-bucket-name",
    "region": "ap-northeast-2"
  }
}
```

- **Repository 검증:** 저장소가 정상적으로 생성되었는지 검증 API를 사용해 확인합니다.

```text
POST /_snapshot/your_snapshot_repository/_verify
```

정상 응답이 나오면 저장소 설정이 올바르게 적용된 것입니다.

---

## 5. Elasticsearch Keystore에서 AWS 키 확인 및 제거

![Elasticsearch S3 Snapshot Keystore Troubleshooting image 2](/assets/images/wp/elasticsearch-s3-keystore/elasticsearch-s3-keystore-2.png)

만약 이전에 잘못된 AWS 자격 증명이 Elasticsearch keystore에 저장되어 있다면, 이를 제거해야 합니다.

- **Keystore 목록 확인:** 아래 명령어로 keystore에 저장된 모든 키를 확인합니다.

```text
./bin/elasticsearch-keystore list
./elasticsearch-keystore list
```

- **특정 키 제거:** 예를 들어, s3.client.default.access_key와 s3.client.default.secret_key가 존재한다면 아래와 같이 제거합니다.

```text
./bin/elasticsearch-keystore remove s3.client.default.access_key
./bin/elasticsearch-keystore remove s3.client.default.secret_key
```

- **노드 재시작:** keystore에서 키를 제거한 후, 모든 노드를 재시작하여 올바른 인스턴스 프로파일(IAM Role) 자격 증명이 적용되도록 합니다.

---

## 6. 노드 간 통신(Open Port) 확인

클러스터 내 각 노드가 서로 통신할 수 있어야 S3 스냅샷 작업과 클러스터 동기화가 정상적으로 이루어집니다.

## a. Telnet 또는 Netcat을 이용한 연결 테스트

- **Telnet 사용 예시:**

```text
telnet <노드_IP> 9300
```

예를 들어, node-1의 IP가 10.1.45.14인 경우:

```text
telnet 10.1.45.14 9300
```

연결이 성공하면 해당 포트가 열려 있음을 의미합니다. ✨

- **Netcat 사용 예시:**

```text
nc -zv <노드_IP> 9300
```

예를 들어:

```text
nc -zv 10.1.45.14 9300
```

## b. 방화벽 및 네트워크 설정 점검

- **보안 그룹 및 네트워크 ACL:** AWS 보안 그룹이나 네트워크 ACL 설정에서 9300번 포트(노드 간 통신용)와 9200번 포트(HTTP 통신용)가 서로 허용되어 있는지 확인합니다.
- **라우팅 테이블 확인:** 모든 노드가 동일한 서브넷 또는 올바른 라우팅 경로를 가지고 있는지 점검합니다. 한 노드만 라우팅 테이블이 다르면 다른 노드와의 통신이 차단될 수 있으므로, 해당 설정을 수정해야 합니다.

---

## 결론

문제의 근본 원인은 한 노드의 라우팅 테이블 차이와 keystore에 캐시된 잘못된 AWS 키로 인해 S3 접근 시 “InvalidAccessKeyId” 오류가 발생한 것입니다.

따라서, 다음 단계로 문제를 해결할 수 있습니다.

1. **Elasticsearch keystore에서 잘못된 AWS 키 제거:**

- ./bin/elasticsearch-keystore list 명령어로 저장된 키를 확인합니다.
- ./bin/elasticsearch-keystore remove s3.client.default.access_key 및 ./bin/elasticsearch-keystore remove s3.client.default.secret_key 명령어로 키를 제거합니다.
- 제거 후 모든 노드를 재시작하여 캐시된 자격 증명이 초기화되도록 합니다.

2. **노드 간 통신(Open Port) 확인:**

- telnet 또는 nc -zv 명령어를 사용해 각 노드의 9300 포트(및 필요시 9200 포트)가 열려 있는지 테스트합니다.
- AWS 보안 그룹, 네트워크 ACL, 라우팅 테이블 설정을 점검하여 모든 노드가 서로 통신할 수 있도록 설정합니다.

이와 같이 keystore에서 잘못된 AWS 키를 제거하고, 클러스터 내 노드 간 네트워크 통신을 보장하면 IAM Role 기반 자격 증명을 통한 S3 접근 문제가 해결됩니다. 🔧💪

이 글이 여러분의 Elasticsearch 클러스터에서 S3 스냅샷 문제를 해결하는 데 도움이 되길 바랍니다. 질문이나 추가 이슈가 있다면 댓글로 남겨주세요! 😊👍
---

## 실무 적용 및 아키텍처 보강 가이드

### 전 노드 Keystore 일관성 검증 및 자동화

Elasticsearch의 S3 스냅샷은 마스터 노드뿐만 아니라 모든 데이터 노드가 각자 보유한 샤드를 S3로 직접 업로드하므로, 클러스터 내 단 한 대의 노드라도 `s3.client.default.access_key`가 누락되거나 오타가 있으면 리포지토리 검증이 실패합니다.

### `reload_secure_settings` API와 리포지토리 캐시 초기화

Keystore 값을 변경한 뒤에는 `POST /_nodes/reload_secure_settings` API를 호출하여 메모리에 로드된 시크릿을 갱신하고, S3 플러그인이 기존 세션을 계속 물고 있는 경우 스냅샷 리포지토리 정의만 삭제(`DELETE /_snapshot/<repo>`)했다가 재등록합니다(S3 내 실제 백업 데이터는 삭제되지 않음).

### 정적 Access Key 대신 EC2 IAM Role / IRSA 활용

AWS EC2나 EKS 위에서 Elasticsearch를 운영할 때는 정적 IAM Access Key를 Keystore에 넣는 대신, EC2 Instance Profile(IMDSv2)이나 EKS IRSA를 통해 S3 버킷 최소 권한(`s3:ListBucket`, `s3:GetObject`, `s3:PutObject`, `s3:DeleteObject`)을 위임하면 키 회전 시의 캐싱 장애를 근본적으로 예방할 수 있습니다.

### S3 Gateway VPC Endpoint를 통한 백업 트래픽 비용·보안 최적화

대용량 인덱스 스냅샷이 NAT 게이트웨이를 경유하면 막대한 데이터 처리 비용이 발생하므로, VPC에 S3 Gateway Endpoint를 생성하여 백업 트래픽이 AWS 내부 백본망으로만 전송되도록 구성합니다.

### 운영 점검 및 검증 매트릭스

| 점검 단계 | 검증 대상 | 권장 검증 방법 | 목표 상태 |
| :--- | :--- | :--- | :--- |
| **1단계: Elasticsearch S3 스냅샷 인증 실패 원인 분석** | 핵심 설정 및 정책 정합성 | `Elasticsearch S3 스냅샷 인증 실패 원인 분석` 설정 감사 및 자동화 스캔 | 전체 마스터·데이터 노드 간 elasticsearch.keystore 설정 불일치 및 캐시된 구 자격 증명 문제 |
| **2단계: 노드 간 네트워크(9200/9300) 및 S3 엔드포인트 점검** | 핵심 설정 및 정책 정합성 | `노드 간 네트워크(9200/9300) 및 S3 엔드포인트 점검` 설정 감사 및 자동화 스캔 | 클러스터 내부 Transport 통신(9300/TCP) 및 S3 VPC 엔드포인트 라우팅 무결성 검증 |
| **3단계: 무중단 Keystore 정리 및 리포지토리 재등록 절차** | 핵심 설정 및 정책 정합성 | `무중단 Keystore 정리 및 리포지토리 재등록 절차` 설정 감사 및 자동화 스캔 | 불필요 키 제거, reload_secure_settings API 호출, 스냅샷 리포지토리 재연결 실무 가이드 |

## 실무 적용 체크리스트

- [ ] 클러스터 내 모든 마스터 및 데이터 노드에서 elasticsearch-keystore list 출력이 100% 동일한지 확인한다
- [ ] Keystore 자격 증명 갱신 후 POST /_nodes/reload_secure_settings 호출 및 GET /_snapshot/<repo>/_verify 검증을 수행한다
- [ ] 가능한 경우 정적 AWS Access Key 대신 EC2 IAM Role 또는 EKS IRSA 기반 임시 자격 증명으로 S3 리포지토리 인증을 전환한다
- [ ] 대용량 스냅샷 전송 비용 절감과 보안을 위해 VPC 내 S3 Gateway Endpoint가 라우팅 테이블에 연결되어 있는지 확인한다
- [ ] SLM(Snapshot Lifecycle Management) 정책을 설정하고 일일 스냅샷 성공 여부를 모니터링 시스템과 연동한다

### 연관 기술 가이드

- [AWS 클라우드 핵심 요약: 알아두면 쓸모 있는 EC2와 네트워크 아키텍처 이야기]({% post_url 2024-10-26-AWS_EC2_And_Network_Architecture_Summary %})
- [AWS 클라우드 보안 완벽 가이드: IAM부터 EKS까지 보안 아키텍처]({% post_url 2026-01-14-AWS_Cloud_Security_Complete_Guide_IAMFrom_EKSTo_Security_Architecture %})
