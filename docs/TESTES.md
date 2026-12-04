# Testes e validação do GAME27

## Testes automatizados

A suíte `tests/test_game27.py` possui oito testes baseados em executáveis sintéticos. Ela verifica, entre outros cenários, backups corrompidos ou de outra edição, restauração anterior, exigência de manifesto, heurística por tamanho, comportamento de `--ignore-sha256` e caminhos de saída.

Executar com:

```bash
python -m unittest discover -s tests -v
```

Esses testes verificam a lógica do patcher. Não são uma validação binária dos executáveis comerciais originais.

## Teste manual

O mantenedor confirmou a aprovação do teste funcional do GAME27 no DOSBox. As capturas em `screenshots/` documentam o jogo original, uma demonstração com moldura experimental e o GAME27 com as artes originais.
