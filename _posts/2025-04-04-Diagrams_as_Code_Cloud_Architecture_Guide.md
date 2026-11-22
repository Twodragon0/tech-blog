---
layout: post
title: "코드로 그리는 클라우드 아키텍처: Diagrams 활용 가이드"
date: 2025-04-04 10:57:29 +0900
last_modified_at: 2025-04-04T10:57:32+09:00
categories: [devops, cloud]
tags: [Diagrams, Python, Architecture, Diagrams-as-Code]
excerpt: "클라우드 시스템 아키텍처를 설계하고 문서화하는 작업은 매우 중요합니다. 하지만 매번 GUI 기반의 툴을 사용해 다이어그램을 그리는 것은 번거롭고, 버전 관리 측면에서도 어려움이 있습니다. 이에 Python 코드를 통해 다이어그램을 자동으로 생성할 수 있는 Diagrams 라이브러리가 주목받고 있습니다."
description: "클라우드 시스템 아키텍처를 설계하고 문서화하는 작업은 매우 중요합니다. 하지만 매번 GUI 기반의 툴을 사용해 다이어그램을 그리는 것은 번거롭고, 버전 관리 측면에서도 어려움이 있습니다. 이에 Python 코드를 통해 다이어그램을 자동으로 생성할 수 있는 Diagrams 라이브러리가 주목받고 있습니다."
keywords: [Diagrams, Python, Architecture, Diagrams-as-Code]
author: Twodragon
comments: true
image: /assets/images/2025-04-04-Diagrams_as_Code_Cloud_Architecture_Guide.png
image_alt: "Diagrams as Code Cloud Architecture Guide"
toc: true
original_url: https://2twodragon.com/diagrams-as-code/
summary_card:
  title: "코드로 그리는 클라우드 아키텍처: Diagrams 활용 가이드"
  period: "2025-04-04"
  audience: "클라우드 아키텍트, DevOps 엔지니어, 테크니컬 라이터"
  categories:
    - { class: "devops", label: "DevOps" }
    - { class: "cloud", label: "클라우드" }
  tags:
    - "Diagrams"
    - "Python"
    - "Architecture"
    - "Diagrams-as-Code"
  highlights:
    - { source: "Python Diagrams 기반 Diagrams as Code(DaC)", title: "GUI 드래그앤드롭 대신 Python 코드로 AWS·Azure·GCP·K8s·온프레미스 아키텍처 다이어그램 자동 생성" }
    - { source: "가상환경·Graphviz·한글 폰트 및 Jupyter 통합", title: "venv 격리 설치, Graphviz 렌더링 엔진, 나눔폰트 한글 깨짐 해결 및 Jupyter 실시간 미리보기" }
    - { source: "AWS EKS 하이브리드 VPN 아키텍처 모듈형 코드", title: "On-premises(Palo Alto·CoreDNS)와 AWS(Site-to-Site VPN·TGW·EKS·Resolver) 클러스터 및 엣지 시각화" }
---

{% include ai-summary-card.html %}

> 이 글은 2twodragon.com(워드프레스)에서 2025-04-04에 처음 게시된 글을 옮긴 것입니다.

<!-- wp-post-upgraded:v1 -->
## Executive Summary

> **경영진 브리핑**: 클라우드 및 하이브리드 인프라 설계도를 Python 코드로 작성하여 Git 버전 관리와 CI/CD 문서화 자동화를 실현하는 Diagrams(Diagrams as Code) 라이브러리의 환경 구성과 AWS EKS Site-to-Site VPN 아키텍처 구현 예제를 다룹니다.

### 위험 스코어카드

| 주요 위협 및 취약점 | 위험도 | 비즈니스 영향 | 핵심 완화 조치 |
| :--- | :---: | :--- | :--- |
| **다이어그램 코드 내 실제 프로덕션 민감 IP·계정 ID 노출** | Medium | 퍼블릭 Git 저장소에 실제 사내 프라이빗 IP, AWS Account ID, 내부 도메인명이 포함된 코드가 커밋됨 | RFC 1918/5737 예시 대역 사용 및 PR 시크릿·민감정보 리뷰 수행 |
| **수동 GUI 다이어그램과 실제 인프라(IaC) 간 드리프트** | Medium | 인프라 변경 후 아키텍처 문서가 갱신되지 않아 침해 사고 대응 및 보안 심사 시 잘못된 토폴로지 참조 | Terraform/Helm 변경 PR에 Diagrams 코드 업데이트를 함께 포함 |
| **CI/CD 렌더링 환경의 시스템 패키지(Graphviz/폰트) 누락** | Low | 로컬에서는 생성되던 다이어그램이 CI 러너에서 Graphviz 미설치나 한글 폰트 부재로 깨짐 | Docker 컨테이너 또는 GitHub Actions 워크플로우에 graphviz·fonts-nanum 명시 설치 |

### 핵심 아키텍처 및 보안 비교

| 영역 / 구분 | 세부 구성 및 특징 | 아키텍처·보안 영향 | 실무 권장 기준 |
| :--- | :--- | :--- | :--- |
| **버전 관리 및 코드 리뷰** | GUI 도구(draw.io, Visio): 바이너리 또는 복잡한 XML로 Git diff 불가 | Diagrams as Code(Python): 줄 단위 명확한 Git diff 및 PR 코드 리뷰 가능 | 아키텍처 변경 이력 완벽 추적 |
| **일관성 및 재사용성** | 작성자마다 아이콘 크기, 배치, 화살표 스타일이 달라짐 | Graphviz 레이아웃 엔진과 Python 함수·모듈화로 전사 표준 스타일 자동 강제 | 멀티 환경(Dev/Stage/Prod) 다이어그램 템플릿화 |
| **CI/CD 자동화 연동** | 수동 이미지 내보내기(Export) 후 위키·문서에 수동 업로드 | GitHub Actions에서 코드 푸시 시 PNG/SVG 자동 빌드 및 문서 사이트 배포 | 항상 최신 인프라 상태와 동기화된 문서 유지 |

클라우드 시스템 아키텍처를 설계하고 문서화하는 작업은 매우 중요합니다. 하지만 매번 GUI 기반의 툴을 사용해 다이어그램을 그리는 것은 번거롭고, 버전 관리 측면에서도 어려움이 있습니다. 이에 Python 코드를 통해 다이어그램을 자동으로 생성할 수 있는 **Diagrams** 라이브러리가 주목받고 있습니다.

## Diagrams란?

Diagrams는 Python 코드를 이용해 클라우드 인프라와 온프레미스 네트워크 등의 시스템 아키텍처를 시각적으로 표현할 수 있는 오픈소스 라이브러리입니다.  
이 도구는 AWS, Azure, GCP, Kubernetes, Alibaba Cloud, Oracle Cloud와 같은 주요 클라우드 서비스뿐만 아니라, 온프레미스 노드와 다양한 프로그래밍 언어 및 프레임워크도 지원합니다. 코드를 기반으로 다이어그램을 작성하기 때문에 Git 등의 버전 관리 도구를 활용해 변경 이력을 쉽게 관리할 수 있다는 장점이 있습니다.

## 설치 및 환경 구성

Diagrams를 사용하려면 Python 3.6 이상과 Graphviz가 필요합니다. 여기서는 가상환경을 통해 프로젝트별 독립 환경을 구성하는 방법을 소개합니다.

### 1. 가상환경 생성 및 활성화

터미널에서 아래 명령어를 통해 가상환경을 생성합니다.

```text
python3 -m venv env
```

생성한 가상환경을 활성화합니다.

- **macOS / Linux:**`source env/bin/activate`
- **Windows:**`env\Scripts\activate`

가상환경이 활성화되면 프롬프트 앞에 `(env)`가 표시됩니다.

### 2. 필요한 패키지 설치

가상환경이 활성화된 상태에서 다음 명령어로 Diagrams를 설치합니다.

```bash
pip install diagrams
```

또한 Diagrams는 Graphviz에 의존하므로 시스템에 Graphviz가 설치되어 있어야 합니다.  
운영체제별 설치 방법은 다음과 같습니다.

- **Ubuntu/Debian:**`sudo apt-get install graphviz`
- **macOS (Homebrew 사용 시):**`brew install graphviz`
- **Windows:**  
  [Graphviz 공식 웹사이트](https://graphviz.org/download/)에서 설치 파일을 다운로드 후 설치하고, 환경 변수 PATH에 추가합니다.

## Quick Start: 간단한 예제

가상환경과 필수 패키지가 모두 설치되었다면, 간단한 예제 코드를 작성해보세요. 예를 들어, 아래의 Python 코드를 작성하고 실행하면 `web_service.png` 이미지 파일이 생성됩니다.

```python
from diagrams import Diagram
from diagrams.aws.compute import EC2
from diagrams.aws.network import ELB

with Diagram("Web Service", show=False):
    ELB("lb") >> EC2("web") 
```

코드 몇 줄만으로 클라우드 아키텍처 다이어그램을 손쉽게 생성할 수 있습니다.

## Jupyter Notebook에서 활용하기

매번 터미널에서 실행하고 생성된 이미지를 확인하는 것이 번거로울 수 있습니다. 이런 경우 Jupyter Notebook을 활용하면, 코드 수정 후 바로 결과를 시각적으로 확인할 수 있어 개발 효율성이 크게 향상됩니다.

1.  **Jupyter Notebook 환경 구성**  
    Docker 및 Docker Compose를 활용하여 Jupyter Notebook 환경을 빠르게 구성할 수 있습니다. Docker 환경 내 터미널에서 Graphviz와 Diagrams를 설치하세요.`sudo apt update sudo apt install graphviz sudo pip3 install diagrams`
2.  **Notebook 내 코드 실행 및 이미지 출력**  
    Notebook 셀에 Diagrams 예제 코드를 작성한 후 실행하면, 사이드 메뉴나 파일 브라우저에 생성된 이미지 파일을 확인할 수 있습니다. 또한, 아래 코드를 통해 Notebook 내에서 이미지를 바로 출력할 수도 있습니다.`from IPython.display import Image Image(filename='web_service.png')`

## 다이어그램에서 한글 지원하기

다이어그램에 한글을 포함시키려 할 때, 기본적으로 한글이 깨지는 문제가 발생할 수 있습니다. 이를 해결하려면 시스템에 한글 폰트를 설치해야 합니다. 예를 들어, Ubuntu나 Debian 기반 시스템에서는 아래 명령어를 사용합니다.

```bash
sudo apt-get install -y fonts-nanum
```

설치가 완료된 후 다이어그램을 다시 생성하면 한글이 정상적으로 출력되는 것을 확인할 수 있습니다.

---

## Diagrams를 활용한 AWS EKS VPN 아키텍처 다이어그램 생성하기

클라우드 인프라를 코드로 관리하는 Diagrams 라이브러리는 AWS, Azure, GCP 등 주요 클라우드 제공사의 아키텍처 요소와 온프레미스 구성요소를 모두 지원합니다. 이를 통해 Git 등의 버전 관리 시스템과 통합하여 변경 이력을 체계적으로 관리할 수 있습니다.

이번 포스팅에서는 Python 코드를 이용해 온프레미스 네트워크와 AWS 클라우드 환경 간 VPN 터널, DNS, 방화벽, ALB 및 EKS 클러스터 간의 통신 흐름을 포함한 다이어그램을 작성하는 방법을 살펴보겠습니다.

![Diagrams as Code Cloud Architecture Guide image 1](/assets/images/2025-04-04-Diagrams_as_Code_Cloud_Architecture_Guide.png)

## 단계별 코드 구성 예제

아래 코드는 Diagrams 라이브러리를 이용하여 AWS EKS VPN 아키텍처를 4단계 모듈로 나누어 시각화하는 예제입니다.  
코드를 실행하면 “AWS EKS VPN Architecture (Static Routing, IKEv2)”라는 이름의 이미지 파일이 생성됩니다.

### 1. 모듈 임포트 및 다이어그램 컨텍스트 설정

```python
from diagrams import Diagram, Cluster, Edge
from diagrams.aws.network import SiteToSiteVpn, TransitGateway, Route53, ALB
from diagrams.aws.compute import EKS
from diagrams.onprem.network import Internet
from diagrams.onprem.client import User
from diagrams.onprem.dns import Coredns
from diagrams.generic.network import Firewall as PaloAlto

graph_attr = {"splines": "ortho"}
```

### 2. 온프레미스 네트워크(User Access 및 DNS·방화벽) 정의

```python
with Diagram("AWS EKS VPN Architecture (Static Routing, IKEv2)", show=False, direction="LR", graph_attr=graph_attr):
    with Cluster("On-premises Network"):
        with Cluster("User Access"):
            wifi_users = User("Wi-Fi Users")
            wifi = Internet("Wi-Fi")
            wifi_users >> Edge(color="black") >> wifi
        with Cluster("DNS & Firewall"):
            dns_onprem, palo_fw = Coredns("On-prem DNS Server"), PaloAlto("Palo Alto Firewall")
            wifi >> Edge(color="blue") >> [dns_onprem, palo_fw]
            dns_onprem >> Edge(color="blue") >> palo_fw
```

### 3. AWS 클라우드 VPC(EKS 및 Route53 Resolver) 구성

```python
    with Cluster("AWS Cloud Environment"):
        vpn, tgw = SiteToSiteVpn("AWS Site-to-Site VPN"), TransitGateway("AWS Transit Gateway")
        with Cluster("EKS VPC (192.168.0.0/16)"):
            eks_cluster, alb = EKS("EKS Cluster"), ALB("ALB (Internal)")
            alb >> Edge(color="blue", label="Forward Traffic") >> eks_cluster
        with Cluster("Resolver VPC (192.168.100.0/24)"):
            resolver_inbound = Route53("Resolver Inbound Endpoint")
            resolver_inbound >> Edge(color="blue", label="DNS Query") >> eks_cluster
```

### 4. Transit Gateway 및 Site-to-Site VPN 터널 연결

```python
        tgw - Edge(color="gray", style="dashed") - [eks_cluster, resolver_inbound]
        vpn - Edge(color="gray", style="dashed") - tgw

    # VPN Tunnel (AWS <-> On-prem) 및 ALB 보안 그룹 경로 연결
    palo_fw - Edge(color="gray", style="dashed", label="VPN Tunnel") - vpn
    palo_fw >> Edge(color="purple", style="dashed", label="ALB SG / VPC Routes") >> alb
```

## 코드 설명

- **온프레미스 네트워크 구성**
  - **User Access 클러스터:**  
    Wi-Fi 사용자를 나타내는 `User("Wi-Fi Users")`와 Wi-Fi 네트워크를 나타내는 `Internet("Wi-Fi")`를 정의합니다.
  - **DNS & Firewall 클러스터:**  
    온프레미스 DNS 서버(`Coredns("On-prem DNS Server")`)와 Palo Alto 방화벽(`PaloAlto("Palo Alto Firewall")`)을 구성하고, 각 요소 간의 양방향 통신 경로(파란색/녹색 엣지)를 설정합니다.
- **AWS 클라우드 환경 구성**
  - **VPN 및 Transit Gateway:**  
    AWS Site-to-Site VPN과 Transit Gateway를 통해 온프레미스 네트워크와 AWS 환경을 연결합니다.
  - **AWS VPCs 클러스터:**
    - **EKS VPC (192.168.0.0/16):**  
      EKS 클러스터(`EKS("EKS Cluster")`)와 내부 ALB(`ALB("ALB (Internal)")`)를 포함하며, ALB와 EKS 간의 트래픽 흐름을 표현합니다.
    - **Resolver VPC (192.168.100.0/24):**  
      Route53 Resolver Inbound Endpoint(`Route53("Resolver Inbound Endpoint")`)를 사용하여 DNS Resolution 통신 경로를 구성합니다.
  - **내부 통신 연결:**  
    Transit Gateway를 통해 EKS 클러스터와 Resolver Inbound Endpoint가 연결되고, VPN 터널을 통해 온프레미스와 AWS 클라우드 간의 통신이 이루어집니다.
- **온프레미스 대역 적용**
  - Palo Alto 방화벽에서 ALB Security Group 및 VPC Subnet Routes에 온프레미스 IP 대역이 추가됨을 나타내는 엣지를 설정하여, 외부 요청이 내부로 유입되는 경로를 명시합니다.

## 결론

Diagrams는 코드로 클라우드 아키텍처를 손쉽게 그릴 수 있는 강력한 도구입니다. Diagrams 라이브러리를 사용하면 몇 줄의 코드로 복잡한 클라우드 인프라 아키텍처를 시각화할 수 있으며, 코드 기반으로 다이어그램을 작성하기 때문에 Git을 통한 버전 관리와 협업이 용이합니다.  
이와 같이 AWS, 온프레미스 네트워크, DNS, 방화벽 등 다양한 구성요소를 코드로 표현해 인프라 설계를 체계적으로 관리해보세요!

- **코드 기반**으로 다이어그램을 생성하므로 Git을 통해 변경 이력을 관리할 수 있음.
- **다양한 클라우드 플랫폼 및 온프레미스** 환경을 지원해 인프라 설계 및 문서화 작업을 단순화
- 또한, **Jupyter Notebook**과 연계하여 실시간으로 결과를 확인할 수 있는 점은 개발 및 문서화에 큰 이점을 제공

다이어그램을 통한 인프라 아키텍처 관리(또는 DaC, Diagrams as Code)는 점점 더 중요해지는 DevOps 환경에서 큰 역할을 하며, 여러분의 클라우드 인프라를 더욱 효율적으로 관리할 수 있도록 도와줄 것입니다.

## 참고 사이트

- [Diagrams 공식 홈페이지](https://diagrams.mingrammer.com/)
- [Diagrams GitHub Repository](https://github.com/mingrammer/diagrams)
- [Diagrams Getting Started 문서](https://diagrams.mingrammer.com/docs/getting-started/installation)

---

이와 같이 Diagrams를 활용하여 클라우드 아키텍처를 코드로 관리하는 방법에 대해 살펴보았습니다. 여러분의 인프라 설계 및 문서화 작업에 도움이 되길 바랍니다.
---

## 실무 적용 및 아키텍처 보강 가이드

### GitHub Actions 기반 아키텍처 다이어그램 CI 자동 빌드

저장소에 Python 다이어그램 스크립트(`.py`)가 커밋될 때마다 GitHub Actions에서 `graphviz`와 `fonts-nanum`, `diagrams` 패키지를 설치하고 이미지를 자동 렌더링해 문서 페이지나 위키에 반영하는 파이프라인을 구축할 수 있습니다.

### 클러스터(Cluster) 계층화와 직교(Ortho) 엣지 가독성 튜닝

`graph_attr={"splines": "ortho"}` 옵션을 적용하면 복잡한 네트워크 연결선이 직각으로 정돈되며, 요청(`color="blue"`), 응답(`color="green"`), 제어/터널(`style="dashed"`)별로 `Edge` 색상을 표준화하면 보안 심사 시 트래픽 흐름을 명확히 전달할 수 있습니다.

### 보안 심사(ISMS-P)용 네트워크 구성도 작성 시 주의사항

아키텍처 구성도에는 VPC/서브넷 경계, 방화벽(Palo Alto, Security Group), 암호화 터널(IPsec VPN), 그리고 로깅·DNS 경로를 명확한 클러스터 블록으로 구분하고 외부 공개 문서에는 비식별화된 예시 IP 대역을 사용합니다.

### Terraform/IaC 저장소와의 디렉터리 동거 전략

Terraform 모듈 디렉터리 내부에 `architecture/diagram.py`를 함께 배치하면, 인프라 코드를 수정하는 엔지니어가 동일한 PR에서 아키텍처 다이어그램 코드까지 즉시 업데이트할 수 있어 문서 드리프트를 방지합니다.

### 운영 점검 및 검증 매트릭스

| 점검 단계 | 검증 대상 | 권장 검증 방법 | 목표 상태 |
| :--- | :--- | :--- | :--- |
| **1단계: Python Diagrams 기반 Diagrams as Code(DaC)** | 핵심 설정 및 정책 정합성 | `Python Diagrams 기반 Diagrams as Code(DaC)` 설정 감사 및 자동화 스캔 | GUI 드래그앤드롭 대신 Python 코드로 AWS·Azure·GCP·K8s·온프레미스 아키텍처 다이어그램 자동 생성 |
| **2단계: 가상환경·Graphviz·한글 폰트 및 Jupyter 통합** | 핵심 설정 및 정책 정합성 | `가상환경·Graphviz·한글 폰트 및 Jupyter 통합` 설정 감사 및 자동화 스캔 | venv 격리 설치, Graphviz 렌더링 엔진, 나눔폰트 한글 깨짐 해결 및 Jupyter 실시간 미리보기 |
| **3단계: AWS EKS 하이브리드 VPN 아키텍처 모듈형 코드** | 핵심 설정 및 정책 정합성 | `AWS EKS 하이브리드 VPN 아키텍처 모듈형 코드` 설정 감사 및 자동화 스캔 | On-premises(Palo Alto·CoreDNS)와 AWS(Site-to-Site VPN·TGW·EKS·Resolver) 클러스터 및 엣지 시각화 |

## 실무 적용 체크리스트

- [ ] Python 가상환경(venv)과 시스템 Graphviz 패키지, 한글 폰트(fonts-nanum)가 개발 및 CI 환경에 모두 설치되어 있는지 확인한다
- [ ] 아키텍처 다이어그램 코드에 실제 사내 민감 토큰이나 비공개 엔드포인트가 하드코딩되지 않도록 예시 CIDR 대역으로 비식별화한다
- [ ] 트래픽 방향과 성격을 직관적으로 식별할 수 있도록 요청·응답·VPN 터널·라우팅 규칙별 Edge 색상과 라벨 규칙을 표준화한다
- [ ] 인프라(Terraform/K8s) 변경 PR 작성 시 동일한 저장소 내의 Diagrams Python 코드도 함께 업데이트하여 문서 정합성을 유지한다
- [ ] GitHub Actions 워크플로우를 통해 다이어그램 스크립트 실행 및 PNG/SVG 산출물 생성이 에러 없이 통과하는지 자동 검증한다

### 연관 기술 가이드

- [AWS Site-to-Site VPN 기반의 EKS 클러스터 접근을 위한 최종 아키텍처 구성도]({% post_url 2025-03-31-AWS_Site-to-Site_VPN_EKS_Cluster_Access_Architecture %})
- [클라우드 보안 8기 2주차: AWS 보안 아키텍처 핵심 VPC부터 GuardDuty까지]({% post_url 2025-12-05-Cloud_Security_8Batch_2Week_AWS_Security_Architecture_Core_VPCFrom_GuardDutyTo_Complete_Conquer %})
