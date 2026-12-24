# Motor de Distribuição de Recursos em Situações de Emergência

**Aplicação acadêmica fictícia**, destinada exclusivamente à demonstração de algoritmos e programação orientada a objetos. Não é um sistema para orientar decisões emergenciais reais.

## Requisitos

- Python 3.10 ou superior (desenvolvido para Python 3.11).
- Apenas biblioteca padrão; nenhuma instalação de pacote externo é necessária.

## Execução

Abra o terminal na pasta do projeto:

```bash
python main.py
```

No Windows, também é possível:

```powershell
py main.py
```

## Testes automatizados

Na pasta raiz:

```bash
python -m unittest discover -s tests -v
```

## Funcionalidades

- Cadastro de regiões, recursos, estoques e solicitações.
- Criticidade de 1 a 5 e compatibilidade opcional por região.
- Três políticas substituíveis: criticidade, proporcional e maximização de pedidos completos.
- Reservas e entregas parciais, cancelamento do saldo não entregue e redistribuição.
- Dependências com rejeição de referências inexistentes, autorreferência e ciclos.
- Histórico com política e fotografia de prioridade no momento da decisão.
- Cópias independentes para simulações e comparação de estratégias.
- Verificação de conservação do estoque e consistência entre pedidos e inventário.
- CLI para carregar o cenário obrigatório ou cadastrar novos cenários.

## Regras algorítmicas adotadas

1. **Criticidade:** ordena por criticidade decrescente e, em empate, ID crescente. Reserva parcialmente até esgotar o estoque.
2. **Proporcional:** calcula quotas sobre as demandas pendentes elegíveis. Usa o método dos maiores restos: primeiro atribui o piso de cada quota e distribui as unidades restantes pelas maiores partes fracionárias. Empates seguem criticidade decrescente e ID crescente. Como o estoque não supera a demanda total, nenhuma quota excede a demanda.
3. **Maximização:** maximiza a quantidade de solicitações integralmente atendidas por tipo de recurso. Como cada pedido consome uma quantidade positiva fixa e os pedidos não podem ser fracionados para contar como completos, ordenar por demanda crescente e selecionar enquanto couber produz o maior número possível de pedidos completos. Empates seguem criticidade decrescente e ID crescente. O saldo não é usado em pedidos parciais, pois isso não aumenta o objetivo.
4. **Dependências:** a solicitação dependente só fica elegível quando cada pré-requisito estiver integralmente entregue, não apenas reservado.
5. **Cancelamento:** libera apenas a reserva ainda não entregue. Entregas são preservadas e o pedido cancelado não pode receber novas reservas.
6. **Simulação:** cada política opera em cópia profunda do cenário-base.

## Exemplo obrigatório

A opção 1 carrega os dados do enunciado. A opção 10 compara as três políticas em cópias independentes. Para conferir a distribuição de água por criticidade, selecione a opção 4, estratégia 1 e recurso `AGUA`.

O resultado esperado para água por criticidade é Alfa 400, Gama 500, Beta 100 e Delta 0. Na política proporcional, o método dos maiores restos resulta em Alfa 286, Beta 214, Gama 357 e Delta 143. Na maximização, são completados três pedidos: Alfa 400, Beta 300 e Delta 200 (ou outra combinação ótima conforme desempate documentado; neste projeto o critério secundário é criticidade e ID).

## Limitações conhecidas

- A persistência é em memória; ao encerrar, o cenário não é salvo.
- A interface permite cadastrar dependências depois de criar os pedidos; a criação inicial de pedidos na CLI não inclui dependências.
- O motor faz reservas. A entrega é uma operação separada, para deixar explícita a diferença entre reservar e entregar.
- A comparação automática executa as estratégias a partir do estado-base atual, em cópias isoladas, e simula a entrega integral das quantidades reservadas por cada política. Assim, a métrica "entregue" é comparável sem transformar reserva em entrega no domínio. Para uma comparação inicial limpa, use o cenário recém-carregado.
- A opção 12 permite criar solicitações adicionais depois de carregar um cenário, por exemplo um pedido de transporte dependente de um pedido de gerador.
- O problema de maximização é resolvido para pedidos independentes concorrentes de um mesmo recurso em uma rodada congelada, conforme o escopo do enunciado.

## Organização

- `domain/`: entidades, estoque e agregado de cenário.
- `strategies/`: políticas de alocação.
- `services/`: execução do motor e simulação.
- `tests/`: testes com `unittest`.
- `cli.py`: interface textual.
- `main.py`: ponto de entrada.
- `MODELAGEM.md`: decisões de projeto e conceitos de Python.
- `MATRIZ_RASTREABILIDADE.md`: ligação entre requisitos, código e testes.
