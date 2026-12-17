---
layout: post
title: "Cloudflare, CloudFront, S3의 통합 CORS 구성 및 보안 최적화 가이드"
date: 2025-03-28 18:41:23 +0900
last_modified_at: 2025-03-28T18:41:28+09:00
categories: [cloud, security]
tags: [Cloudflare, CloudFront, S3, CORS]
excerpt: "CloudFront, Cloudflare, S3의 개념과 CORS의 필요성 및 보안적 위협요인에 대한 이해를 통합적으로 정리한 문서 입니다. Amazon S3(Simple Storage Service) 는 AWS에서 제공하는 객체 스토리지 서비스입니다. 주로 정적 웹사이트 호스팅이나 파일(이미지, 영상 등) 저장 용도로 많이 사용됩니다."
description: "CloudFront, Cloudflare, S3의 개념과 CORS의 필요성 및 보안적 위협요인에 대한 이해를 통합적으로 정리한 문서 입니다. Amazon S3(Simple Storage Service) 는 AWS에서 제공하는 객체 스토리지 서비스입니다. 주로 정적 웹사이트 호스팅이나 파일(이미지, 영상 등) 저장 용도로 많이 사용됩니다."
keywords: [Cloudflare, CloudFront, S3, CORS]
author: Twodragon
comments: true
image: /assets/images/2025-03-28-Cloudflare_CloudFront_S3_CORS_And_Security_Optimization.png
image_alt: "Cloudflare CloudFront S3 CORS and Security Optimization"
toc: true
original_url: https://2twodragon.com/cloudflare-cloudfront-s3/
summary_card:
  title: "Cloudflare, CloudFront, S3의 통합 CORS 구성 및 보안 최적화 가이드"
  period: "2025-03-28"
  audience: "클라우드·CDN 엔지니어, 프론트엔드·플랫폼 아키텍트, 웹 보안 담당자"
  categories:
    - { class: "cloud", label: "클라우드" }
    - { class: "security", label: "보안" }
  tags:
    - "Cloudflare"
    - "CloudFront"
    - "S3"
    - "CORS"
  highlights:
    - { source: "Cloudflare → CloudFront → S3 다중 CDN 아키텍처", title: "엣지 보안(Cloudflare WAF/DDoS)과 AWS 백본 캐싱(CloudFront) 및 오리진 스토리지(S3) 결합 구조" }
    - { source: "계층 간 CORS 헤더 유실 원인과 해결", title: "S3 CORS 규칙, CloudFront Origin Request/Response Headers 정책, Cloudflare 캐시 키 정합성 확보" }
    - { source: "오리진 직접 우회 차단(OAC 및 보안 헤더)", title: "CloudFront Origin Access Control(OAC)로 S3 퍼블릭 노출을 차단하고 HSTS·CSP 보안 헤더 내재화" }
---

{% include ai-summary-card.html %}

> 이 글은 2twodragon.com(워드프레스)에서 2025-03-28에 처음 게시된 글을 옮긴 것입니다.

<!-- wp-post-upgraded:v1 -->
## Executive Summary

> **경영진 브리핑**: Cloudflare, Amazon CloudFront, Amazon S3를 연동한 정적 에셋·웹 서비스 아키텍처에서 빈번히 발생하는 CORS(Cross-Origin Resource Sharing) 헤더 누락·캐시 충돌 원인을 계층별로 진단하고, OAC(Origin Access Control) 기반 S3 비공개 보호 및 보안 최적화 구성을 정리합니다.

### 위험 스코어카드

| 주요 위협 및 취약점 | 위험도 | 비즈니스 영향 | 핵심 완화 조치 |
| :--- | :---: | :--- | :--- |
| **CORS 오류 해결을 위해 Access-Control-Allow-Origin: * 와 자격 증명 허용 혼용** | High | 임의의 외부 악성 도메인에서 인증된 API·민감 리소스를 교차 출처로 읽어들일 위험 | 정확한 허용 도메인(Origin) 명시 및 정적 공개 에셋과 인증 API 분리 |
| **CloudFront가 Origin 헤더를 S3로 전달하지 않아 비-CORS 응답이 캐싱됨** | Medium | 최초 비-CORS 요청의 응답이 캐싱된 후 다른 도메인에서 CORS 요청 시 헤더 누락으로 브라우저 차단 | CloudFront에서 Origin 및 Access-Control-Request-* 헤더 포워딩 및 캐시 키 포함 |
| **S3 버킷을 퍼블릭 웹 엔드포인트로 열어 CDN 우회 접근 허용** | High | 공격자가 Cloudflare WAF와 CloudFront를 우회해 S3 버킷 URL로 직접 대량 요청 및 데이터 수집 | S3 Block Public Access 활성화 및 CloudFront OAC(Origin Access Control) 전용 허용 |

### 핵심 아키텍처 및 보안 비교

| 영역 / 구분 | 세부 구성 및 특징 | 아키텍처·보안 영향 | 실무 권장 기준 |
| :--- | :--- | :--- | :--- |
| **1계층: Cloudflare (Edge)** | DNS, 글로벌 DDoS 방어, WAF, Bot Management | Origin 헤더를 업스트림(CloudFront)으로 통과시키고 캐시 오염 방지 | Full (Strict) SSL/TLS 적용 및 Transform Rules 검증 |
| **2계층: Amazon CloudFront** | AWS 글로벌 엣지 캐싱 및 S3 OAC 서명 연동 | `CORS-S3Origin` 요청 정책 + `SimpleCORS` 또는 커스텀 Response Headers Policy 연결 | Origin 헤더를 캐시 키에 포함하고 OPTIONS 메서드 캐싱 |
| **3계층: Amazon S3 (Origin)** | 정적 파일, 폰트, 이미지, 프론트엔드 번들 원본 저장 | 버킷 CORS JSON에 허용 `AllowedOrigins`, `AllowedMethods(GET, HEAD)` 명시 | Block Public Access 켜기 + OAC(SigV4) 버킷 정책만 허용 |

**CloudFront, Cloudflare, S3의 개념과 CORS의 필요성 및 보안적 위협요인에 대한 이해를 통합적으로 정리한 문서**입니다.

![Cloudflare CloudFront S3 CORS and Security Optimization image 1](/assets/images/2025-03-28-Cloudflare_CloudFront_S3_CORS_And_Security_Optimization.png)

---

## 개념 및 보안 이슈 요약

## Amazon S3란?

<strong>Amazon S3(Simple Storage Service)</strong>는 AWS에서 제공하는 객체 스토리지 서비스입니다. 주로 정적 웹사이트 호스팅이나 파일(이미지, 영상 등) 저장 용도로 많이 사용됩니다.

---

## CloudFront란?

**CloudFront**는 AWS가 제공하는 글로벌 CDN(콘텐츠 전송 네트워크) 서비스로, 웹 콘텐츠를 사용자에게 빠르고 효율적으로 전달합니다. S3 같은 원본(origin)의 콘텐츠를 캐싱하고 글로벌 엣지 로케이션에서 빠르게 제공합니다.

---

## Cloudflare란?

**Cloudflare**는 CDN과 DNS, 웹 방화벽(WAF), DDoS 보호를 통합 제공하는 서비스입니다. 웹사이트의 성능 향상과 보안을 강화하기 위해 CloudFront와 함께 구성하여 사용하기도 합니다.

---

## CORS란? (Cross-Origin Resource Sharing)

CORS는 서로 다른 도메인 간의 자원 요청(리소스 요청)을 브라우저가 허용하도록 규정하는 보안 메커니즘입니다.

브라우저 보안 정책인 **동일 출처 정책(Same-Origin Policy)** 은 원칙적으로 서로 다른 도메인 간의 자원 접근을 제한합니다. 하지만 API, 이미지, 동영상과 같은 리소스를 외부 도메인에서 접근하려면 CORS 설정을 통해 접근을 명시적으로 허용해야 합니다.

## CORS가 필요한 이유

- API 요청이나 정적 콘텐츠를 서로 다른 도메인에서 안전하게 호출할 수 있도록 허용하기 위함입니다.
- CORS를 설정하지 않으면 브라우저가 외부 도메인의 리소스를 차단하여 서비스 이용이 어려워집니다.

---

## CORS 설정 시 위협 요인 및 보안의 중요성

CORS를 잘못 설정하면 아래와 같은 보안 위협이 발생할 수 있습니다.

**⚠️ 주요 위협 요인:**

- **무분별한 허용(\*) 설정 시 민감한 리소스 노출 위험**
- 공격자가 악성 웹사이트를 통해 사용자의 브라우저에서 민감한 데이터에 접근하거나 변조 가능
- 잘못된 헤더 설정으로 불필요한 리소스 접근 허용, 데이터 탈취 가능성 존재

**🔒 보안이 중요한 이유:**

- CORS는 외부 도메인 접근 허용 여부를 결정하는 중요한 보안 정책입니다.
- 특히 금융정보, 개인정보와 같이 민감한 데이터가 포함된 API 및 콘텐츠 제공 시, 엄격하고 명시적인 CORS 정책이 필수적입니다.

---

아래는 **위의 개념과 중요성을 기반으로 Cloudflare + CloudFront + Amazon S3를 이용한 CORS의 안전한 구성 및 보안 최적화 방법**을 단계별로 통합한 내용입니다.

---

## 권장 구성 구조

```text
[Client] 
  ↓ HTTPS
[Cloudflare (DNS/WAF)]
  ↓ HTTPS (Full-Strict SSL)
[CloudFront (CDN, Response Headers)]
  ↓ HTTPS (Origin Access Control)
[Amazon S3 (Origin)]
```

---

## 권장 헤더 설정 값 (시간 환산)

| **헤더** | **설정값** | **분(minute)** | **시간(hour)** | **일(day)** |
|----|----|----|----|----|
| Access-Control-Max-Age | **600초** | 10분 | 0.1667시간 | 약 0.00694일 |
| Strict-Transport-Security | **31536000초** | 525600분 | 8760시간 | 365일 (1년) |

- Access-Control-Max-Age → **10분** (최적의 성능과 보안 균형)
- Strict-Transport-Security → **1년** (보안 최적 권장값)

---

## Amazon S3의 엄격한 CORS 구성 예시

AWS 콘솔 → S3 → 버킷 선택 → 권한 → CORS 구성:

```json
[
  {
    "AllowedHeaders": ["Authorization", "Content-Type", "X-Requested-With"],
    "AllowedMethods": ["GET", "HEAD", "OPTIONS"],
    "AllowedOrigins": ["https://mydomain.com"],
    "ExposeHeaders": ["ETag"],
    "MaxAgeSeconds": 600
  }
]
```

- 반드시 명시된 특정 도메인만 허용 (절대 \* 사용 금지)
- 최소한의 헤더와 메서드만 허용

---

## CloudFront의 Response Headers Policy 설정

AWS CloudFront → Policies → Response Headers Policy:

## CORS 권장 설정

| **항목**                      | **값**                      |
|-------------------------------|-----------------------------|
| Access-Control-Allow-Origin   | `https://mydomain.com`        |
| Access-Control-Allow-Methods  | GET, HEAD, OPTIONS          |
| Access-Control-Allow-Headers  | Authorization, Content-Type |
| Access-Control-Max-Age        | 600                         |
| Access-Control-Expose-Headers | ETag                        |

## Security Headers 설정 (권장)

| **항목**                  | **값**                                       |
|---------------------------|----------------------------------------------|
| Strict-Transport-Security | max-age=31536000; includeSubDomains; preload |
| X-Content-Type-Options    | nosniff                                      |
| X-Frame-Options           | DENY 또는 SAMEORIGIN                         |
| X-XSS-Protection          | 1; mode=block                                |

---

## Cloudflare를 통한 CloudFront 앞단 보호 (DNS/WAF 구성)

## DNS만 사용하는 경우 (Private DNS)

- 간단히 DNS만 Cloudflare로 관리, CDN 역할은 CloudFront가 전담

| **타입** | **이름**         | **대상**                     | **프록시 상태**      |
|----------|------------------|------------------------------|----------------------|
| CNAME    | cdn.mydomain.com | d111111abcdef.cloudfront.net | DNS only (회색 구름) |

---

## DNS + WAF 적용한 고급 보안 구성 (권장)

- Proxy 활성화하여 Cloudflare의 WAF로 보호 (DDoS, Bot 관리 등)

| **타입** | **이름** | **대상** | **프록시 상태** |
|----|----|----|----|
| CNAME | cdn.mydomain.com | d111111abcdef.cloudfront.net | Proxy 활성화 (주황색) |

- SSL/TLS Encryption 모드: **Full (Strict)** 설정 필수 (CloudFront ACM 인증서 필요)
- Cloudflare IP만 CloudFront 접근 허용 설정

---

## CloudFront + Cloudflare 구성 시 주의사항 및 권장 설정

- Cloudflare의 Proxy 활성화 시 일부 CloudFront 고유 헤더는 제거될 수 있음
- Cloudflare로 인해 Client IP는 CF-Connecting-IP 헤더를 통해 확인 필요
- AWS CloudFront의 접근을 Cloudflare IP 대역으로 제한하여 보안 향상

---

## 월간 예상 비용 예시 (트래픽 1TB 기준)

| **서비스** | **항목** | **비용** | **비고** |
|----|----|----|----|
| Amazon S3 | 스토리지 | \$0.025/GB | 월 1TB 사용시 약 **\$25.60** |
| CloudFront | 트래픽 | \$0.114/GB <br>(서울 기준) | 월 1TB 사용시 약 **\$116.74** |
| Cloudflare | DNS/WAF | \$25 (Pro Plan 기준) | 무제한 트래픽 포함 |

- **월 총 예상 비용**: 약 **\$167.34**

---

## 최종 권장 구성 요약 및 결론

- Cloudflare + CloudFront + S3를 결합한 구성은 성능과 보안을 균형있게 최적화합니다.
- 명시적이고 엄격한 CORS 정책으로 데이터 보안 위협을 방지합니다.
- Cloudflare WAF를 통해 외부 공격으로부터 강력한 보호를 제공합니다.

이 구성을 통해 높은 보안성과 안정성을 갖춘 웹 인프라를 구축할 수 있습니다.
### 아키텍처 설계 및 보안 통제 핵심 요약

`Cloudflare, CloudFront, S3의 통합 CORS 구성 및 보안 최적화 가이드`에서 다룬 핵심 구성 요소들을 프로덕션 환경에 적용할 때는 인증·권한(IAM), 네트워크 경계 보호, 그리고 감사 로깅의 3대 계층을 함께 검증해야 합니다.

---

## 실무 적용 및 아키텍처 보강 가이드

### CORS 캐시 중독(Cache Poisoning/Mismatch) 방지 메커니즘

CDN이 `Origin` 요청 헤더를 캐시 키(Cache Key)에 포함하지 않으면, `Origin` 헤더 없이 들어온 첫 요청의 응답(CORS 헤더 없음)이 엣지에 캐싱되어 이후 정상 프론트엔드 도메인의 CORS 요청까지 모두 실패하므로 CloudFront의 `Managed-CORS-S3Origin` 정책을 반드시 연결해야 합니다.

### CloudFront Origin Access Control(OAC)을 통한 S3 완전 비공개화

레거시 OAI(Origin Access Identity) 대신 최신 OAC를 구성하여 S3 버킷의 퍼블릭 액세스를 100% 차단하고, S3 버킷 정책에서 `cloudfront.amazonaws.com` 서비스 프린시펄과 특정 CloudFront 배포 ARN(`AWS:SourceArn`)만 읽기 권한을 갖도록 제한합니다.

### Preflight(OPTIONS) 요청 캐싱을 통한 응답 지연 최적화

브라우저가 교차 출처 요청 전 보내는 `OPTIONS` 프리플라이트 왕복 지연을 줄이기 위해 S3 CORS 설정과 CloudFront Response Headers Policy에서 `Access-Control-Max-Age: 86400`을 설정하고 CloudFront에서 `OPTIONS` 응답을 캐싱합니다.

### 운영 점검 및 검증 매트릭스

| 점검 단계 | 검증 대상 | 권장 검증 방법 | 목표 상태 |
| :--- | :--- | :--- | :--- |
| **1단계: Cloudflare → CloudFront → S3 다중 CDN 아키텍처** | 핵심 설정 및 정책 정합성 | `Cloudflare → CloudFront → S3 다중 CDN 아키텍처` 설정 감사 및 자동화 스캔 | 엣지 보안(Cloudflare WAF/DDoS)과 AWS 백본 캐싱(CloudFront) 및 오리진 스토리지(S3) 결합 구조 |
| **2단계: 계층 간 CORS 헤더 유실 원인과 해결** | 핵심 설정 및 정책 정합성 | `계층 간 CORS 헤더 유실 원인과 해결` 설정 감사 및 자동화 스캔 | S3 CORS 규칙, CloudFront Origin Request/Response Headers 정책, Cloudflare 캐시 키 정합성 확보 |
| **3단계: 오리진 직접 우회 차단(OAC 및 보안 헤더)** | 핵심 설정 및 정책 정합성 | `오리진 직접 우회 차단(OAC 및 보안 헤더)` 설정 감사 및 자동화 스캔 | CloudFront Origin Access Control(OAC)로 S3 퍼블릭 노출을 차단하고 HSTS·CSP 보안 헤더 내재화 |

## 실무 적용 체크리스트

- [ ] S3 버킷의 퍼블릭 액세스를 전면 차단(Block Public Access)하고 CloudFront OAC(Origin Access Control)를 통해서만 접근되도록 버킷 정책을 검증한다
- [ ] CloudFront 동작(Behavior) 설정에서 Origin Request Policy로 Managed-CORS-S3Origin이 연결되어 Origin 헤더가 S3까지 전달되는지 확인한다
- [ ] S3 CORS 설정의 AllowedOrigins에 와일드카드(*) 대신 실제 서비스 프론트엔드 도메인 목록을 명시하고 MaxAgeSeconds를 설정한다
- [ ] CORS 설정 변경 후 CloudFront 캐시 무효화(Invalidation)와 Cloudflare 퍼지(Purge Cache)를 순서대로 실행한 뒤 curl -I -H 'Origin: ...'으로 응답 헤더를 검증한다
- [ ] Cloudflare SSL/TLS 모드를 Full (Strict)로 설정하고 HSTS, X-Content-Type-Options: nosniff 등 보안 응답 헤더를 활성화한다

### 연관 기술 가이드

- [클라우드 보안 8기 6주차: AWS WAF·CloudFront 보안 아키텍처와 GitHub DevSecOps 실전]({% post_url 2026-01-08-Cloud_Security_Course_8Batch_6Week_AWS_WAF_CloudFront_Security_Architecture_And_GitHub_DevSecOps_Practical %})
- [포스트모템: Next.js SSR 에러, Cloudflare 차단, ALB 5XX 장애 분석]({% post_url 2026-01-16-Postmortem_NextJS_SSR_Error_Cloudflare_Blocking_ALB_5XX_Incident_Analysis %})
