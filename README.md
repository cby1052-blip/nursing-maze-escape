# 🏥 간호학과 건물 탈출 – 미로찾기

야간 실습이 끝났는데 정전으로 건물이 깜깜해졌다!
간호학과 학생이 되어 5층 시뮬레이션 실습실부터 1층 로비까지 미로 같은 건물을 탈출하는 HTML 게임이에요.

**▶ 플레이:** https://cby1052-blip.github.io/nursing-maze-escape/

![sprites](sprites/out/nurse_sheet_8x.png)

## 규칙
- 각 층에서 💳 **출입카드**를 찾아 계단으로 내려가요.
- 계단 문은 **간호 퀴즈**를 맞혀야 열려요 (틀리면 +10초).
- 🔋 배터리로 손전등을 충전하고, 🩹 간호 키트는 보너스 점수.
- 👮 경비 아저씨에게 걸리면 층 입구로 돌아가요 (+5초).
- 조작: 방향키 / WASD / 화면 버튼 / 스와이프

## 그래픽
캐릭터·타일·아이템 픽셀아트는 [sprite-forge](https://github.com/isabellagreco1997/sprite-forge) (MIT)로 만들었어요.
`sprites/make_sprites.py`를 실행하면 스프라이트를 다시 만들어 `index.html`에 넣어줘요.

```
pip install pillow numpy scipy
pip install git+https://github.com/isabellagreco1997/sprite-forge
python sprites/make_sprites.py
```
