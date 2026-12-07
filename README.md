# mytftp: 파이썬으로 구현한 TFTP 클라이언트

Python 소켓 API(UDP)로 작성한 **TFTP 클라이언트**입니다. RFC 1350을 따르며 `tftpd-hpa` 서버와 파일을 주고받습니다.

## 기능

- **get**: 서버에서 파일을 다운로드합니다 (RRQ).
- **put**: 서버로 파일을 업로드합니다 (WRQ).
- 서버 주소는 **도메인 이름**(예: `genie.pcu.ac.kr`)과 **IP 주소**(예: `203.250.133.88`)를 모두 받습니다.
- `-p port` 옵션으로 서버 포트를 지정합니다 (기본값 69).
- RRQ/WRQ와 DATA/ACK에 응답이 없으면 1초 간격으로 최대 5번 재전송하고, 그래도 응답이 없으면 오류를 출력하고 종료합니다.
- 서버의 ERROR 패킷을 처리합니다. `File not found`(1), `File already exists`(6) 등 모든 오류코드를 출력합니다.
- 전송 모드는 `octet`(바이너리)이고, 512바이트 블록 단위로 보냅니다.
- 서버가 새로 연 포트(TID)로 이후 메시지를 보냅니다.

## 요구 사항

- Python 3.6 이상 (외부 라이브러리 없음)

## 사용법

```
$ mytftp host [-p port] [get|put] filename
```

```bash
# 실행 권한 부여 및 mytftp 명령으로 등록 (Linux)
$ chmod +x mytftp.py
$ sudo ln -s $(pwd)/mytftp.py /usr/local/bin/mytftp

# 다운로드
$ mytftp 203.250.133.88 get tftp.conf

# 업로드
$ mytftp 203.250.133.88 put tftp.txt

# 도메인 이름 + 포트 지정
$ mytftp genie.pcu.ac.kr -p 9988 put tftp.txt
```

`python3 mytftp.py 203.250.133.88 get tftp.conf`처럼 직접 실행해도 됩니다.

## 실행 예

```
$ mytftp 203.250.133.88 get nofile.txt
=> RRQ message: b'\x00\x01nofile.txt\x00octet\x00'
Error: File not found. (File not found)

$ mytftp 203.250.133.88 -p 9999 get a.txt
=> RRQ message: b'\x00\x01a.txt\x00octet\x00'
timeout, retransmit previous message (1/5)
...
timeout, retransmit previous message (5/5)
Error: No response from server after 5 tries.
```

## 파일 구성

| 파일 | 설명 |
|---|---|
| `mytftp.py` | TFTP 클라이언트 소스 코드 |
| `README.md` | 이 문서 |
