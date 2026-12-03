# Instruções do repositório

## Mensagens de commit

Ao criar ou renomear commits, use Conventional Commits no formato
`tipo(escopo opcional): descrição`. Escolha o tipo pelo conteúdo da mudança:
`feat` para funcionalidades, `fix` para correções, `docs` para documentação,
`test` para testes, `refactor` para refatoração e `chore` para manutenção.
Use o idioma adotado pelo repositório e siga instruções explícitas do usuário.

## Registro de experimentos

Consulte [EXPERIMENTOS.md](EXPERIMENTOS.md) antes de planejar ou executar uma
simulação. Atualize o arquivo na mesma tarefa sempre que uma configuração
experimental for definida, executada, repetida ou interrompida, inclusive se o
usuário rodar a simulação e pedir a análise dos resultados.

Registre o cenário, os modos, a janela simulada, os parâmetros relevantes e
as pastas de saída. Use `metrics.json` para verificar a janela efetiva e os
resultados, e consulte `decisions.jsonl` quando reportar decisões de
rerroteamento ou uso de créditos. Marque as execuções como planejadas,
concluídas ou interrompidas. Preencha os resultados quando houver evidência
nos arquivos de saída e preserve o histórico das execuções anteriores.
