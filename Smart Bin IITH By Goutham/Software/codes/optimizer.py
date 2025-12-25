import numpy as np
from scipy.spatial.distance import cdist
from sklearn.cluster import KMeans
import matplotlib.pyplot as plt
from dataclasses import dataclass
from typing import List, Tuple
import pandas as pd

@dataclass
class Bin:
    id: str
    lat: float
    lon: float
    fill_level: float
    zone: str
    priority: int = 0
    
    def __post_init__(self):
        if self.fill_level >= 85:
            self.priority = 3
        elif self.fill_level >= 70:
            self.priority = 2
        elif self.fill_level >= 50:
            self.priority = 1
        else:
            self.priority = 0

class RouteOptimizer:
    
    def __init__(self, depot_location: Tuple[float, float] = (17.4485, 78.3908)):
        self.depot = depot_location
        self.routes = []
        
    def haversine_distance(self, coord1: Tuple[float, float], 
                           coord2: Tuple[float, float]) -> float:
        lat1, lon1 = coord1
        lat2, lon2 = coord2
        
        R = 6371 
        
        dlat = np.radians(lat2 - lat1)
        dlon = np.radians(lon2 - lon1)
        
        a = (np.sin(dlat / 2) ** 2 + 
             np.cos(np.radians(lat1)) * np.cos(np.radians(lat2)) * np.sin(dlon / 2) ** 2)
        
        c = 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))
        
        return R * c
    
    def calculate_distance_matrix(self, bins: List[Bin]) -> np.ndarray:
        coords = [(self.depot[0], self.depot[1])]
        coords.extend([(bin.lat, bin.lon) for bin in bins])
        
        n = len(coords)
        distance_matrix = np.zeros((n, n))
        
        for i in range(n):
            for j in range(n):
                if i != j:
                    distance_matrix[i][j] = self.haversine_distance(
                        coords[i], coords[j]
                    )
        
        return distance_matrix
    
    def filter_bins_for_collection(self, bins: List[Bin], 
                                   threshold: float = 70.0) -> List[Bin]:
        return [bin for bin in bins if bin.fill_level >= threshold]
    
    def nearest_neighbor_tsp(self, bins: List[Bin]) -> Tuple[List[Bin], float]:
        if len(bins) == 0:
            return [], 0.0
        
        distance_matrix = self.calculate_distance_matrix(bins)
        n = len(bins) + 1
        
        visited = [False] * n
        route = [0]
        visited[0] = True
        current = 0
        total_distance = 0
        
        while len(route) < n:
            nearest_dist = float('inf')
            nearest_idx = -1
            
            for i in range(n):
                if not visited[i] and distance_matrix[current][i] < nearest_dist:
                    nearest_dist = distance_matrix[current][i]
                    nearest_idx = i
            
            if nearest_idx == -1:
                break
                
            route.append(nearest_idx)
            visited[nearest_idx] = True
            total_distance += nearest_dist
            current = nearest_idx
        
        total_distance += distance_matrix[current][0]
        route.append(0)
        
        optimized_bins = [bins[i-1] for i in route[1:-1]]
        
        return optimized_bins, total_distance
    
    def two_opt_improvement(self, route: List[Bin], 
                            distance_matrix: np.ndarray) -> Tuple[List[Bin], float]:
        improved = True
        best_route = route.copy()
        
        while improved:
            improved = False
            for i in range(1, len(best_route) - 1):
                for j in range(i + 1, len(best_route)):
                    new_route = best_route[:i] + best_route[i:j][::-1] + best_route[j:]
                    
                    old_dist = self.calculate_route_distance(best_route, distance_matrix)
                    new_dist = self.calculate_route_distance(new_route, distance_matrix)
                    
                    if new_dist < old_dist:
                        best_route = new_route
                        improved = True
                        break
                if improved:
                    break
        
        total_distance = self.calculate_route_distance(best_route, distance_matrix)
        return best_route, total_distance
    
    def calculate_route_distance(self, route: List[Bin], 
                                 distance_matrix: np.ndarray) -> float:
        if len(route) == 0:
            return 0.0
        
        total = distance_matrix[0][route.index(route[0]) + 1]
        
        for i in range(len(route) - 1):
            idx1 = route.index(route[i]) + 1
            idx2 = route.index(route[i+1]) + 1
            total += distance_matrix[idx1][idx2]
        
        total += distance_matrix[route.index(route[-1]) + 1][0]
        
        return total
    
    def cluster_based_routing(self, bins: List[Bin], 
                              num_trucks: int = 2) -> List[Tuple[List[Bin], float]]:
        if len(bins) <= num_trucks:
            num_trucks = 1
        
        coords = np.array([[bin.lat, bin.lon] for bin in bins])
        
        kmeans = KMeans(n_clusters=num_trucks, random_state=42)
        clusters = kmeans.fit_predict(coords)
        
        routes = []
        for cluster_id in range(num_trucks):
            cluster_bins = [bin for i, bin in enumerate(bins) 
                           if clusters[i] == cluster_id]
            
            if cluster_bins:
                optimized_route, distance = self.nearest_neighbor_tsp(cluster_bins)
                routes.append((optimized_route, distance))
        
        return routes
    
    def priority_based_routing(self, bins: List[Bin], 
                               truck_capacity: int = 20) -> List[List[Bin]]:
        sorted_bins = sorted(bins, 
                            key=lambda x: (x.priority, x.fill_level), 
                            reverse=True)
        
        routes = []
        current_route = []
        
        for bin in sorted_bins:
            if len(current_route) < truck_capacity:
                current_route.append(bin)
            else:
                routes.append(current_route)
                current_route = [bin]
        
        if current_route:
            routes.append(current_route)
        
        return routes
    
    def optimize_route(self, bins: List[Bin], 
                       strategy: str = 'nearest_neighbor',
                       **kwargs) -> dict:
        collection_bins = self.filter_bins_for_collection(
            bins, 
            threshold=kwargs.get('threshold', 70.0)
        )
        
        if not collection_bins:
            return {
                'route': [],
                'distance': 0,
                'bins_collected': 0,
                'strategy': strategy
            }
        
        if strategy == 'nearest_neighbor':
            route, distance = self.nearest_neighbor_tsp(collection_bins)
            return {
                'route': route,
                'distance': distance,
                'bins_collected': len(route),
                'strategy': strategy,
                'estimated_time': distance * 3,
                'fuel_saved': self._calculate_savings(len(collection_bins), distance)
            }
        
        elif strategy == 'two_opt':
            initial_route, _ = self.nearest_neighbor_tsp(collection_bins)
            distance_matrix = self.calculate_distance_matrix(collection_bins)
            route, distance = self.two_opt_improvement(initial_route, distance_matrix)
            return {
                'route': route,
                'distance': distance,
                'bins_collected': len(route),
                'strategy': strategy,
                'estimated_time': distance * 3,
                'fuel_saved': self._calculate_savings(len(collection_bins), distance)
            }
        
        elif strategy == 'cluster':
            num_trucks = kwargs.get('num_trucks', 2)
            routes = self.cluster_based_routing(collection_bins, num_trucks)
            return {
                'routes': routes,
                'num_trucks': num_trucks,
                'total_distance': sum(d for _, d in routes),
                'strategy': strategy
            }
        
        elif strategy == 'priority':
            capacity = kwargs.get('capacity', 20)
            routes = self.priority_based_routing(collection_bins, capacity)
            return {
                'routes': routes,
                'num_routes': len(routes),
                'strategy': strategy
            }
        
        else:
            raise ValueError(f"Unknown strategy: {strategy}")
    
    def _calculate_savings(self, num_bins: int, optimized_distance: float) -> float:
        traditional_distance = num_bins * 2.5
        savings = ((traditional_distance - optimized_distance) / traditional_distance) * 100
        return max(0, savings)

def generate_sample_bins(n=30):
    zones = ['MG_Residential', 'KH_Commercial', 'GC_Industrial', 'HT_Public']
    bins = []
    
    for i in range(n):
        zone = np.random.choice(zones)
        bin_obj = Bin(
            id=f'{zone[:2]}_{i:03d}',
            lat=17.4485 + np.random.uniform(-0.05, 0.05),
            lon=78.3908 + np.random.uniform(-0.05, 0.05),
            fill_level=np.random.randint(40, 100),
            zone=zone
        )
        bins.append(bin_obj)
    
    return bins

if __name__ == "__main__":
    bins = generate_sample_bins(30)
    print(f"Generated {len(bins)} bins")
    
    optimizer = RouteOptimizer(depot_location=(17.4485, 78.3908))
    
    result = optimizer.optimize_route(bins, strategy='nearest_neighbor')
    print(f"Nearest Neighbor Strategy:")
    print(f"Bins collected: {result['bins_collected']}")
    print(f"Total distance: {result['distance']:.2f} km")
    print(f"Fuel saved: {result['fuel_saved']:.1f}%")
    
    result = optimizer.optimize_route(bins, strategy='cluster', num_trucks=2)
    print(f"\nCluster-based Strategy (2 trucks):")
    print(f"Total distance: {result['total_distance']:.2f} km")
    for i, (route, distance) in enumerate(result['routes'], 1):
        print(f"Truck {i}: {len(route)} bins, {distance:.2f} km")