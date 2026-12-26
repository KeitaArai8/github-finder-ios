---
paths:
  - "GitHubFinder/**/*.swift"
  - "Packages/**/*.swift"
---

# テストの規約

- Model（State Holder）の挙動を変更したら、対応するテストを同じ PR で追加・更新する。
- Repository / DataSource の挙動を変更したら、対応するテストを同じ PR で追加・更新する。
- ユニットテストは `Packages/GitHubFinderKit/Tests/GitHubFinderKitTests/` に、Swift Testing（`@Test`、`#expect`、`#require`）で書く。
- 各テストに `// Arrange:`、`// Act:`、`// Assert:` のコメントを付け、コロンのあとに何を用意・実行・検証するかを書く。
- `SearchModel` のテストは `MockSearchHistoryStore` を使い、テスト間で `UserDefaults` の状態を共有しない。
- 通信を差し替えるときは、スイートごとに専用の `MockURLProtocolBase` のサブクラスを使い、スイートに `.serialized` を付ける。`static` の状態がテスト間で干渉するため。
