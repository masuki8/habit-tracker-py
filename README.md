# Habit Tracker
継続したことを記録するアプリ

## 設計書
API仕様: [openapi.yaml](./backend/openapi.yaml)

ER図: [er.drawio](./er.drawio)


## 技術スタック

### バックエンド
- Python 
- Django
- Django Rest Framework

### フロントエンド
- React (Next.js)
- TypeScript
- TailwindCSS

### データベース
- PostgreSQL


## ソース
https://github.com/masuki8/habit-tracker-py


## 工夫した点など
日々の記録をヒートマップで可視化するために、apiの取得方法を試行錯誤した。その中で、Pythonでのデータ取得について、N＋１が発生しないようにするためにはどのようにすべきかなどを学ぶことができた。https://github.com/masuki8/habit-tracker-py

## 所感・反省点
個人開発を通じて、データの取得や各種設定についてより理解を深めて定着をすることができた。
一方で、目標としていたデプロイとOAuthの実装が間に合わなかったことが反省点。
この後、完了できなかったデプロイやOAuthの実装、追加機能開発などを行ないながら、pythonに対してより理解を深めていきたいと思う。