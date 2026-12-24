# Modelagem e decisões técnicas

## 1. Modelo de domínio e responsabilidades

- `Region`: identidade da região, nome e criticidade mutável (1 a 5).
- `ResourceType`: tipo de recurso e regra imutável de compatibilidade. É `frozen=True`, pois a definição do tipo não deve mudar durante uma operação.
- `ResourceStock`: estado quantitativo de um tipo de recurso: estoque inicial, disponível, reservado e entregue.
- `Request`: solicitação identificada, com região, recurso, quantidade, dependências, reserva, entrega e estado.
- `Inventory`: controla as parcelas do estoque e impede transições quantitativas inválidas.
- `Scenario`: agrega regiões, recursos, solicitações, inventário e histórico; coordena operações e invariantes.
- `AllocationEngine`: recebe uma política chamável, obtém um conjunto congelado de pedidos elegíveis e aplica o plano.
- Estratégias: implementam a mesma operação `plan`, podendo ser substituídas sem modificar o domínio.

## 2. Identidade, igualdade e ordenação

Cada solicitação possui ID único no cenário. `Request.__eq__` compara IDs, não endereços de memória nem todos os campos mutáveis. O ID funciona como identidade de domínio. `__lt__` compara quantidade e ID para uma ordenação técnica estável; a prioridade de negócio é explícita em `priority_key`, que ordena criticidade decrescente e ID crescente. Assim, igualdade e prioridade não são confundidas.

Regiões e recursos são indexados por ID. O tipo `ResourceType` é imutável e pode ser compartilhado com segurança em cópias; regiões, solicitações, inventário e histórico são mutáveis e são isolados por `deepcopy`.

## 3. Mutabilidade, referências e cópias

`Scenario` é mutável: reservas, entregas, cancelamentos e criticidades alteram seu estado. `HistoryEntry`, `Allocation` e `ScenarioSummary` são dataclasses congeladas, preservando registros/planos/relatórios já produzidos.

O inventário guarda referências aos mesmos objetos `ResourceType` mantidos pelo cenário. Esse compartilhamento é intencional porque os tipos são imutáveis. `Scenario.clone()` usa `copy.deepcopy`, isolando regiões, pedidos, inventário e histórico. Uma cópia rasa (`copy.copy`) copiaria apenas o contêiner externo e manteria referências aos objetos internos mutáveis; por isso não é usada para simulações independentes.

## 4. Escopos e namespaces

O estado do domínio fica em instâncias, não em variáveis globais. Constantes como `STRATEGIES` são nomes de módulo que mapeiam opções para classes de política. Variáveis locais são usadas nos métodos; `priority_key` acessa explicitamente o cenário recebido por parâmetro. O método `Inventory._validate_positive` é estático porque valida um valor sem depender de estado de instância. Não há necessidade de estado `global` ou `nonlocal` no domínio.

## 5. Atributos e métodos

Atributos de instância guardam dados particulares de cada região, pedido e estoque. Não há atributos mutáveis de classe para compartilhar estoque ou histórico, evitando vazamento de estado entre cenários.

- Métodos de instância: `Scenario.reserve`, `Scenario.deliver`, `Inventory.reserve`; alteram ou consultam o estado da instância.
- Método estático: `Inventory._validate_positive`; valida quantidade sem usar `self` ou `cls`.
- Método de classe: `Scenario.from_data` é uma fábrica alternativa que recebe coleções de entidades e constrói um cenário validado, útil para carregar dados previamente preparados sem depender da CLI. A demonstração complementar abaixo mostra como a fábrica poderia ser estendida para importar pares estruturados:

```python
@classmethod
def from_pairs(cls, name, pairs):
    scenario = cls(name)
    # pairs contém (Region, ResourceType, estoque, Request)
    for region, resource, stock, request in pairs:
        if region.id not in scenario.regions:
            scenario.add_region(region)
        if resource.id not in scenario.resources:
            scenario.add_resource(resource, stock)
        scenario.add_request(request)
    return scenario
```

Esse padrão seria apropriado se a aplicação precisasse importar cenários de uma fonte estruturada; não foi incluído na execução principal para não duplicar a lógica de cadastro.

## 6. Inicialização e invariantes

Construtores validam identificadores, quantidades e criticidade. O cenário valida referências a regiões e recursos antes de inserir pedidos. A inclusão de dependência é transacional: adiciona provisoriamente, detecta ciclo e desfaz a inclusão se falhar.

Toda transição quantitativa verifica a operação antes de alterar os dados. O estoque satisfaz:

`disponível + reservado + entregue = estoque inicial`.

Para cada recurso, as somas das reservas e entregas das solicitações devem coincidir com as parcelas do inventário. Para cada pedido:

`reservado + entregue <= solicitado`.

## 7. Estratégias e funções substituíveis

As políticas compartilham o contrato `plan(scenario, resource_id, request_ids)`. O motor aceita qualquer objeto chamável compatível com esse contrato. O cálculo do plano ocorre antes da aplicação das reservas. A implementação não depende de uma política específica. Na comparação, após reservar, o simulador chama explicitamente `Scenario.deliver` para modelar entrega bem-sucedida; portanto, os relatórios comparam entrega efetiva e o cenário-base não é alterado.

### Criticidade
Ordenação lexicográfica por `(-criticidade, ID)`, seguida de alocação parcial gulosa.

### Proporcional
Quotas exatas são calculadas como `estoque * demanda / demanda_total`. O método dos maiores restos atribui os pisos e distribui o saldo inteiro pelas maiores frações. O total distribuído é exatamente o estoque disponível quando a demanda total é suficiente.

### Maximização
Para maximizar o número de pedidos completos com estoque único e pedidos independentes, a escolha gulosa por menor demanda é ótima: se uma solução contém um pedido maior enquanto um pedido menor não selecionado cabe no mesmo orçamento, trocar o maior pelo menor não reduz a quantidade de pedidos e libera estoque. Repetindo a troca, existe uma solução ótima que seleciona os pedidos em ordem crescente. O algoritmo seleciona essa sequência até o próximo pedido não caber. Não faz alocação parcial com o saldo porque o objetivo conta apenas pedidos completos.

## 8. Protocolos do modelo de dados

`Inventory` implementa `__iter__` e `__len__`, permitindo `for stock in inventory` e `len(inventory)`. `ResourceStock` implementa `__len__` (quantidade disponível) e `__contains__` (se uma quantidade inteira cabe no saldo disponível). São protocolos observáveis e semanticamente ligados à consulta de estoque.

`Region`, `ResourceType`, `ResourceStock` e `Request` fornecem `__str__` para operadores e `__repr__` para inspeção técnica. `Request` define igualdade e ordenação coerentes com ID e critérios técnicos documentados.

## 9. Histórico

Cada evento guarda número sequencial, ação, pedido, recurso, quantidade, política e fotografia da prioridade (criticidade e ID) no momento da decisão. Alterar a criticidade não modifica eventos anteriores.

## 10. Testes

A suíte `unittest` verifica valores esperados, invariantes, rejeições atômicas, dependências, cancelamento, independência de cenários, desempate e protocolos. Execute com `python -m unittest discover -s tests -v`.
