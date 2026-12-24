# Matriz de rastreabilidade

| Requisito / evidência | Implementação | Teste ou demonstração |
|---|---|---|
| RF01 Regiões e criticidade | `domain/models.py:Region` | `test_criticality_change_affects_future_not_past_history` |
| RF02 Recursos, quantidades e restrições | `ResourceType`, `ResourceStock`, `Inventory` | `test_unknown_and_incompatible_resource` |
| RF03 Solicitações identificáveis | `Request`, `Scenario.add_request` | `test_duplicate_and_invalid_quantity_rejected_atomically` |
| RF04 Prioridade configurável | `strategies/base.py`, `priority_key` | `test_tie_break_is_deterministic` |
| RF05 Distribuição total/parcial | `Scenario.reserve`, estratégias | testes de criticidade e proporcional |
| RF06 Incompatibilidade | `ResourceType.is_compatible` | `test_unknown_and_incompatible_resource` |
| RF07 Dependências | `Scenario.add_dependency`, `eligible` | `test_dependency_blocked_until_prerequisite_delivered` |
| RF08 Cancelamento do saldo | `Scenario.cancel` | `test_cancel_releases_only_reserved_balance` |
| RF09 Redistribuição | inventário libera saldo para nova reserva | `test_released_balance_can_be_redistributed` |
| RF10 Reavaliação de prioridade | `Scenario.change_criticality` | `test_criticality_change_affects_future_not_past_history` |
| RF11 Cenários independentes | `Scenario.clone` | `test_scenarios_are_independent` |
| RF12 Comparação e relatórios | `services/simulation.py`, CLI | `test_three_simulations_do_not_mutate_base` |
| Conservação de estoque | `ResourceStock.assert_invariant` | `test_stock_conservation_and_no_overallocation` |
| Entrega só consome reserva | `Inventory.deliver`, `Scenario.deliver` | `test_delivery_cannot_exceed_request_reservation` |
| Ciclo/autorreferência rejeitados | `Scenario._assert_acyclic` | `test_dependency_cycles_and_self_reference_rejected` |
| Operações inválidas atômicas | validação antes de mutação | testes de quantidade, entrega e cancelamento |
| Módulo 00 — Panorama | `README.md`, estrutura modular | executar `python main.py` |
| Módulo 01 — Objeto | entidades em `domain/models.py` | `repr`/`str` e IDs |
| Módulo 02 — Mutabilidade | reservas, entregas, criticidade | testes de cancelamento e alteração |
| Módulo 03 — Referências | referências imutáveis e `deepcopy` | `test_scenarios_are_independent` |
| Módulo 04 — Escopo | parâmetros e namespaces de módulo | inspeção de `priority_key` e ausência de globais de estado |
| Módulo 05 — Atributos | atributos de instância; tipos congelados | criar duas regiões e estoques independentes |
| Módulo 06 — Funções | políticas com contrato substituível | executar as três classes de estratégia |
| Módulo 07 — Classes | classes de domínio e serviço | suíte completa |
| Módulo 08 — Instâncias | objetos independentes por ID | `test_scenarios_are_independent` |
| Módulo 09 — Métodos | instância e estático; classmethod documentado | `Inventory._validate_positive`; seção 5 de `MODELAGEM.md` |
| Módulo 10 — Construtores | validação em `__post_init__` | `test_duplicate_and_invalid_quantity_rejected_atomically` |
| Módulo 11 — Protocolos | `__iter__`, `__len__`, `__contains__` | `test_protocols` |
| Módulo 12 — Representação | `__str__`, `__repr__` | observar `print(obj)` e `repr(obj)` |
| Módulo 13 — Comparação | `Request.__eq__`, `__lt__`, desempates explícitos | `test_tie_break_is_deterministic` |

## Evidência curricular complementar

O requisito de método de classe é apresentado como alternativa de construtor em `MODELAGEM.md`, não como funcionalidade fictícia da regra de negócio. Para demonstrá-lo em código durante a defesa, implementar o método `from_pairs` documentado ou explicar por que não foi incorporado ao fluxo principal. Os demais protocolos e métodos estão implementados e são exercitados pela aplicação/testes.
