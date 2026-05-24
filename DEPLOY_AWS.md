# AWS 배포 가이드

## 도구별 배포 가능 여부

| # | 도구 | AWS 배포 | 이유 |
|---|------|----------|------|
| 01 | 스크린샷 증빙 | ❌ 로컬 전용 | 모니터/GUI 필요 |
| 02 | 복붙 RPA | ❌ 로컬 전용 | 마우스/키보드 제어 필요 |
| 03 | 파일 버전 해결 | ✅ 가능 | 파일 처리만 하면 됨 |
| 04 | 아침 루틴 | ❌ 로컬 전용 | 프로그램 실행 필요 |
| 05 | 멀티채널 발송 | ✅ 가능 | API 호출만 하면 됨 |
| 06 | PDF 도구 | ✅ 가능 | 파일 처리만 하면 됨 |
| 07 | 영수증 매칭 | ✅ 가능 | 파일 처리 + OCR |
| 08 | 회의 시간 탐색 | ✅ 가능 | 데이터 처리만 하면 됨 |
| 09 | 자리비움 감지 | ❌ 로컬 전용 | PC 입력 감지 필요 |
| 10 | 웹 매크로 | ⚠️ 부분 가능 | headless 브라우저로 가능 |

---

## 배포 방식 3가지

### 방식 1: Lambda + API Gateway (서버리스, 추천)
> 가장 저렴하고 관리 부담 없음. 사용한 만큼만 과금.

적합한 도구: 03, 05, 06, 07, 08

```
사용자 → API Gateway → Lambda → (S3에 파일 저장)
```

**장점:** 서버 관리 불필요, 자동 스케일링, 월 100만 건 무료
**단점:** 실행 시간 15분 제한, 패키지 크기 250MB 제한

### 방식 2: EC2 (가상 서버)
> 웹 매크로처럼 브라우저가 필요하거나 오래 걸리는 작업

적합한 도구: 10 (headless), 대용량 파일 처리

```
사용자 → EC2 인스턴스 (Linux) → cron으로 스케줄 실행
```

**장점:** 제한 없음, 자유도 높음
**단점:** 서버 관리 필요, 24시간 과금

### 방식 3: Lambda + S3 + 웹 프론트엔드 (풀스택)
> 비개발자도 웹에서 접속해서 사용할 수 있는 형태

```
웹 브라우저 → S3 정적 웹사이트 (HTML)
              ↓ API 호출
           API Gateway → Lambda
              ↓ 파일 저장/조회
              S3 버킷
```

---

## 실전 배포: Lambda + API Gateway (방식 1)

### 1단계: 프로젝트 구조 변경

```
auto/
├── lambda_functions/
│   ├── pdf_toolkit/
│   │   ├── lambda_function.py    ← Lambda 핸들러
│   │   ├── pdf_toolkit.py        ← 기존 코드
│   │   └── requirements.txt
│   ├── multi_sender/
│   │   ├── lambda_function.py
│   │   ├── multi_sender.py
│   │   └── requirements.txt
│   └── ...
```

### 2단계: Lambda 핸들러 작성 (예: PDF 도구)

```python
# lambda_functions/pdf_toolkit/lambda_function.py
import json
import boto3
import tempfile
from pdf_toolkit import merge_pdfs, add_watermark

s3 = boto3.client('s3')
BUCKET = 'my-auto-tools-bucket'

def lambda_handler(event, context):
    body = json.loads(event['body'])
    action = body['action']

    if action == 'merge':
        # S3에서 파일 다운로드
        files = []
        for key in body['files']:
            tmp = tempfile.NamedTemporaryFile(suffix='.pdf', delete=False)
            s3.download_file(BUCKET, key, tmp.name)
            files.append(tmp.name)

        # 합치기
        output = tempfile.NamedTemporaryFile(suffix='.pdf', delete=False)
        merge_pdfs(files, output.name)

        # S3에 업로드
        result_key = f"results/{body.get('output_name', 'merged.pdf')}"
        s3.upload_file(output.name, BUCKET, result_key)

        # 다운로드 URL 생성 (1시간 유효)
        url = s3.generate_presigned_url(
            'get_object',
            Params={'Bucket': BUCKET, 'Key': result_key},
            ExpiresIn=3600
        )

        return {
            'statusCode': 200,
            'body': json.dumps({'download_url': url})
        }

    elif action == 'watermark':
        # ... 워터마크 로직
        pass

    return {'statusCode': 400, 'body': 'Unknown action'}
```

### 3단계: 배포 (SAM CLI 사용)

```yaml
# template.yaml (AWS SAM)
AWSTemplateFormatVersion: '2010-09-09'
Transform: AWS::Serverless-2016-10-31

Globals:
  Function:
    Timeout: 300
    Runtime: python3.12
    MemorySize: 512

Resources:
  # S3 버킷
  ToolsBucket:
    Type: AWS::S3::Bucket
    Properties:
      BucketName: my-auto-tools-bucket

  # PDF 도구
  PdfToolkitFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: lambda_functions/pdf_toolkit/
      Handler: lambda_function.lambda_handler
      Policies:
        - S3CrudPolicy:
            BucketName: !Ref ToolsBucket
      Events:
        Api:
          Type: Api
          Properties:
            Path: /pdf
            Method: post

  # 멀티채널 발송
  MultiSenderFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: lambda_functions/multi_sender/
      Handler: lambda_function.lambda_handler
      Events:
        Api:
          Type: Api
          Properties:
            Path: /send
            Method: post

  # 영수증 매칭
  ReceiptMatcherFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: lambda_functions/receipt_matcher/
      Handler: lambda_function.lambda_handler
      MemorySize: 1024
      Policies:
        - S3CrudPolicy:
            BucketName: !Ref ToolsBucket
      Events:
        Api:
          Type: Api
          Properties:
            Path: /receipt
            Method: post

  # 회의 시간 탐색
  MeetingFinderFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: lambda_functions/meeting_finder/
      Handler: lambda_function.lambda_handler
      Events:
        Api:
          Type: Api
          Properties:
            Path: /meeting
            Method: post

  # 파일 버전 해결
  VersionResolverFunction:
    Type: AWS::Serverless::Function
    Properties:
      CodeUri: lambda_functions/version_resolver/
      Handler: lambda_function.lambda_handler
      Policies:
        - S3CrudPolicy:
            BucketName: !Ref ToolsBucket
      Events:
        Api:
          Type: Api
          Properties:
            Path: /version
            Method: post
```

### 4단계: 배포 명령어

```bash
# SAM CLI 설치
pip install aws-sam-cli

# AWS 자격 증명 설정
aws configure
# → Access Key, Secret Key, Region(ap-northeast-2) 입력

# 빌드
sam build

# 배포 (처음)
sam deploy --guided
# → Stack Name: auto-tools
# → Region: ap-northeast-2 (서울)
# → 나머지 기본값 Enter

# 이후 업데이트
sam build && sam deploy
```

### 5단계: 사용

배포 완료 후 API 엔드포인트가 생성됩니다:

```
https://abc123.execute-api.ap-northeast-2.amazonaws.com/Prod/pdf
https://abc123.execute-api.ap-northeast-2.amazonaws.com/Prod/send
https://abc123.execute-api.ap-northeast-2.amazonaws.com/Prod/receipt
https://abc123.execute-api.ap-northeast-2.amazonaws.com/Prod/meeting
https://abc123.execute-api.ap-northeast-2.amazonaws.com/Prod/version
```

```bash
# 예: PDF 합치기 요청
curl -X POST https://abc123.execute-api.../Prod/pdf \
  -H "Content-Type: application/json" \
  -d '{"action": "merge", "files": ["doc1.pdf", "doc2.pdf"]}'
```

---

## 예상 비용 (월)

| 항목 | 무료 범위 | 초과 시 |
|------|----------|--------|
| Lambda | 100만 건/월 무료 | $0.20/100만 건 |
| API Gateway | 100만 건/월 무료 (12개월) | $3.50/100만 건 |
| S3 | 5GB 무료 (12개월) | $0.025/GB |
| **소규모 사용 시** | **월 $0~5** | |

---

## 빠른 시작 체크리스트

- [ ] AWS 계정 생성
- [ ] AWS CLI 설치 (`pip install awscli`)
- [ ] SAM CLI 설치 (`pip install aws-sam-cli`)
- [ ] `aws configure`로 자격 증명 설정
- [ ] `sam build && sam deploy --guided`
- [ ] API 엔드포인트 테스트
