from domain.models import Region, ResourceType, Request, DomainError
from domain.scenario import Scenario
from services.allocation import AllocationEngine, STRATEGIES
from services.simulation import compare_strategies, summarize


def build_demo() -> Scenario:
    scenario = Scenario("Cenário obrigatório")
    for rid, name, criticality in [
        ("AL", "Alfa", 5), ("BE", "Beta", 3),
        ("GA", "Gama", 4), ("DE", "Delta", 2)
    ]:
        scenario.add_region(Region(rid, name, criticality))
    for resource_id, name, stock in [
        ("AGUA", "Água", 1000), ("ALIMENTO", "Kits alimentares", 500),
        ("GERADOR", "Geradores", 10), ("VEICULO", "Veículos de transporte", 5)
    ]:
        scenario.add_resource(ResourceType(resource_id, name), stock)
    demands = {
        "AL": {"AGUA": 400, "ALIMENTO": 150, "GERADOR": 4},
        "BE": {"AGUA": 300, "ALIMENTO": 200, "GERADOR": 3},
        "GA": {"AGUA": 500, "ALIMENTO": 250, "GERADOR": 5},
        "DE": {"AGUA": 200, "ALIMENTO": 100, "GERADOR": 2},
    }
    for region_id, resources in demands.items():
        for resource_id, quantity in resources.items():
            scenario.add_request(Request(f"{region_id}_{resource_id}", region_id,
                                         resource_id, quantity))
    return scenario


def show_scenario(scenario):
    print(f"\n=== {scenario.name} ===")
    print("\nESTOQUE")
    for stock in scenario.inventory:
        print(" ", stock)
    print("\nSOLICITAÇÕES")
    for request in sorted(scenario.requests.values(), key=lambda r: r.id):
        region = scenario.regions[request.region_id]
        dependencies = ",".join(sorted(request.dependencies)) or "-"
        print(f"  {request.id:18} {region.name:8} criticidade={region.criticality} "
              f"solicitado={request.quantity:5} reservado={request.reserved:5} "
              f"entregue={request.delivered:5} pendente={request.pending:5} "
              f"status={request.status.value} deps={dependencies}")


def ask_int(prompt):
    raw = input(prompt).strip()
    try:
        return int(raw)
    except ValueError:
        raise DomainError("Digite um número inteiro válido.") from None


def custom_scenario():
    scenario = Scenario("Cenário personalizado")
    print("\nCadastro de regiões (ID vazio encerra).")
    while True:
        rid = input("ID da região: ").strip()
        if not rid:
            break
        name = input("Nome: ").strip()
        criticality = ask_int("Criticidade (1-5): ")
        scenario.add_region(Region(rid, name, criticality))
    if not scenario.regions:
        raise DomainError("Cadastre ao menos uma região.")

    print("\nCadastro de recursos (ID vazio encerra).")
    while True:
        rid = input("ID do recurso: ").strip()
        if not rid:
            break
        name = input("Nome: ").strip()
        stock = ask_int("Estoque inicial: ")
        allowed = input("IDs de regiões compatíveis separados por vírgula (vazio=todas): ").strip()
        allowed_regions = frozenset(x.strip() for x in allowed.split(",") if x.strip()) if allowed else None
        scenario.add_resource(ResourceType(rid, name, allowed_regions), stock)
    if not scenario.resources:
        raise DomainError("Cadastre ao menos um recurso.")

    print("\nCadastro de solicitações (ID vazio encerra).")
    while True:
        rid = input("ID da solicitação: ").strip()
        if not rid:
            break
        region = input("ID da região: ").strip()
        resource = input("ID do recurso: ").strip()
        quantity = ask_int("Quantidade: ")
        scenario.add_request(Request(rid, region, resource, quantity))
    return scenario


def menu():
    print("""
MOTOR DE DISTRIBUIÇÃO DE RECURSOS — SIMULAÇÃO FICTÍCIA
1. Carregar cenário obrigatório
2. Criar cenário personalizado
3. Exibir cenário atual
4. Executar estratégia de distribuição
5. Reservar manualmente
6. Registrar entrega
7. Cancelar solicitação e liberar saldo
8. Alterar criticidade
9. Adicionar dependência
10. Comparar as três estratégias em cópias independentes
11. Exibir histórico
12. Criar nova solicitação
0. Encerrar
""")


def main():
    scenario = None
    while True:
        menu()
        choice = input("Opção: ").strip()
        try:
            if choice == "0":
                print("Encerrando. Até logo!")
                break
            elif choice == "1":
                scenario = build_demo()
                print("Cenário obrigatório carregado.")
            elif choice == "2":
                scenario = custom_scenario()
                print("Cenário personalizado criado.")
            elif scenario is None:
                print("Carregue ou crie um cenário primeiro.")
            elif choice == "3":
                show_scenario(scenario)
            elif choice == "4":
                print("Estratégias: 1=criticidade, 2=proporcional, 3=maximização")
                strategy_key = input("Escolha: ").strip()
                if strategy_key not in STRATEGIES:
                    raise DomainError("Estratégia inválida.")
                resource = input("ID do recurso (vazio=todos): ").strip() or None
                strategy = STRATEGIES[strategy_key]()
                allocations = AllocationEngine(strategy).run(scenario, resource)
                print(f"Reservas realizadas: {allocations}")
            elif choice == "5":
                rid = input("ID da solicitação: ").strip()
                quantity = ask_int("Quantidade a reservar: ")
                scenario.reserve(rid, quantity)
                print("Reserva realizada.")
            elif choice == "6":
                rid = input("ID da solicitação: ").strip()
                quantity = ask_int("Quantidade a entregar: ")
                scenario.deliver(rid, quantity)
                print("Entrega registrada.")
            elif choice == "7":
                rid = input("ID da solicitação: ").strip()
                released = scenario.cancel(rid)
                print(f"Cancelada. Quantidade liberada: {released}")
            elif choice == "8":
                region = input("ID da região: ").strip()
                criticality = ask_int("Nova criticidade (1-5): ")
                scenario.change_criticality(region, criticality)
                print("Criticidade atualizada.")
            elif choice == "9":
                rid = input("ID da solicitação dependente: ").strip()
                dep = input("ID do pré-requisito: ").strip()
                scenario.add_dependency(rid, dep)
                print("Dependência adicionada.")
            elif choice == "10":
                results = compare_strategies(scenario)
                print("\nCOMPARAÇÃO — CENÁRIOS INDEPENDENTES")
                print(f"{'Estratégia':16} {'Entregue':>10} {'Completos':>10} "
                      f"{'Não atendido':>14} {'Disponível':>12} {'Reservado':>10}")
                for name, (_, summary) in results.items():
                    print(f"{name:16} {summary.delivered:10} {summary.complete_requests:10} "
                          f"{summary.unmet_demand:14} {summary.available:12} {summary.reserved:10}")
                print("\nNota: a comparação simula a entrega integral de cada quantidade reservada;")
                print("o cenário original permanece intacto. Os cenários comparados têm histórico próprio.")
            elif choice == "12":
                rid = input("ID da solicitação: ").strip()
                region = input("ID da região: ").strip()
                resource = input("ID do recurso: ").strip()
                quantity = ask_int("Quantidade: ")
                scenario.add_request(Request(rid, region, resource, quantity))
                print("Solicitação criada.")
            elif choice == "11":
                for entry in scenario.history:
                    print(f"#{entry.sequence} {entry.action} pedido={entry.request_id} "
                          f"recurso={entry.resource_id} qtd={entry.quantity} "
                          f"política={entry.policy} prioridade={entry.priority_snapshot} "
                          f"| {entry.note}")
            else:
                print("Opção desconhecida.")
        except (DomainError, AssertionError, ValueError) as error:
            print(f"Operação rejeitada: {error}")
        except (KeyboardInterrupt, EOFError):
            print("\nEncerramento solicitado.")
            break


if __name__ == "__main__":
    main()
