import numpy as np


def run_aco(
    cost_matrix,
    num_ants=20,
    num_iterations=50,
    alpha=1.0,
    beta=2.5,
    evaporation_rate=0.5,
    q=100.0,
    start_node=0,
):
    """
    Karınca Kolonisi Algoritması (ACO) ile en kısa kapalı ring rotasını bulur.

    Parametreler:
        cost_matrix: NxN boyutunda mesafe veya süre matrisi
        num_ants: Her iterasyondaki karınca sayısı
        num_iterations: Toplam iterasyon sayısı
        alpha: Feromon izinin önem ağırlığı
        beta: Mesafe yakınlığının (sezgisel bilginin) önem ağırlığı
        evaporation_rate: Feromon buharlaşma oranı (0-1 arası)
        q: Feromon bırakma sabiti
        start_node: Ring seferinin başlangıç ve bitiş durağı indeksi
    """
    n = len(cost_matrix)
    pheromone = np.ones((n, n), dtype=float)

    # Sezgisel bilgi matrisi (eta = 1 / maliyet), köşegen 0 bırakılır
    heuristic = np.zeros((n, n), dtype=float)
    for i in range(n):
        for j in range(n):
            if i != j and cost_matrix[i][j] > 0:
                heuristic[i][j] = 1.0 / cost_matrix[i][j]

    best_route = None
    best_cost = float("inf")
    history = []

    for _ in range(num_iterations):
        all_routes = []
        all_costs = []

        # Her karınca için tam bir ring turu oluştur
        for _ in range(num_ants):
            route = [start_node]
            visited = {start_node}
            current = start_node

            while len(visited) < n:
                unvisited = [node for node in range(n) if node not in visited]
                probabilities = np.zeros(len(unvisited), dtype=float)

                for idx, nxt in enumerate(unvisited):
                    tau = pheromone[current][nxt] ** alpha
                    eta = heuristic[current][nxt] ** beta
                    probabilities[idx] = tau * eta

                prob_sum = probabilities.sum()
                if prob_sum == 0:
                    probabilities = np.ones(len(unvisited)) / len(unvisited)
                else:
                    probabilities /= prob_sum

                next_node = int(np.random.choice(unvisited, p=probabilities))
                route.append(next_node)
                visited.add(next_node)
                current = next_node

            # Ring seferi olduğu için başlangıç durağına geri dön
            route.append(start_node)
            tour_cost = sum(
                cost_matrix[route[k]][route[k + 1]] for k in range(len(route) - 1)
            )

            all_routes.append(route)
            all_costs.append(tour_cost)

            if tour_cost < best_cost:
                best_cost = tour_cost
                best_route = route.copy()

        # 1. Feromon buharlaşması
        pheromone *= (1.0 - evaporation_rate)

        # 2. Karıncaların geçtiği yollara feromon eklenmesi
        for route, tour_cost in zip(all_routes, all_costs):
            deposit = q / tour_cost
            for k in range(len(route) - 1):
                u, v = route[k], route[k + 1]
                pheromone[u][v] += deposit

        history.append(best_cost)

    return best_route, best_cost, history