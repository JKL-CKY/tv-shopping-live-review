import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta


class OrderService:
    def __init__(self):
        pass

    def load_order_data(self, file_path: str) -> List[Dict[str, Any]]:
        if file_path.endswith('.csv'):
            df = pd.read_csv(file_path)
        elif file_path.endswith('.xlsx'):
            df = pd.read_excel(file_path)
        else:
            raise ValueError("Unsupported file format. Please use CSV or Excel.")

        df.columns = df.columns.str.lower()
        required_columns = ['timestamp', 'order_count']
        for col in required_columns:
            if col not in df.columns:
                raise ValueError(f"Missing required column: {col}")

        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df['seconds'] = (df['timestamp'] - df['timestamp'].min()).dt.total_seconds()

        orders = []
        for _, row in df.iterrows():
            orders.append({
                "timestamp": row['timestamp'].isoformat(),
                "seconds": float(row['seconds']),
                "order_count": int(row['order_count']),
                "gmv": float(row.get('gmv', 0)),
                "viewers": int(row.get('viewers', 0))
            })

        return orders

    def generate_mock_order_data(self, duration_seconds: int = 7200) -> List[Dict[str, Any]]:
        interval = 30
        num_points = duration_seconds // interval

        orders = []
        base_time = datetime.now()

        for i in range(num_points):
            seconds = i * interval
            hour = seconds / 3600

            base_orders = 20
            trend = 10 * hour
            peak1 = 80 * np.exp(-((seconds - 300) / 100) ** 2)
            peak2 = 120 * np.exp(-((seconds - 750) / 120) ** 2)
            peak3 = 60 * np.exp(-((seconds - 2700) / 150) ** 2)
            noise = np.random.normal(0, 10)

            order_count = max(0, int(base_orders + trend + peak1 + peak2 + peak3 + noise))

            timestamp = base_time + timedelta(seconds=seconds)
            orders.append({
                "timestamp": timestamp.isoformat(),
                "seconds": float(seconds),
                "order_count": order_count,
                "gmv": order_count * np.random.uniform(800, 1200),
                "viewers": int(5000 + 2000 * np.sin(seconds / 500) + np.random.normal(0, 500))
            })

        return orders

    def calculate_order_metrics(self, order_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not order_data:
            return {}

        total_orders = sum(o['order_count'] for o in order_data)
        total_gmv = sum(o['gmv'] for o in order_data)
        avg_order_value = total_gmv / total_orders if total_orders > 0 else 0
        peak_orders = max(o['order_count'] for o in order_data)
        avg_viewers = np.mean([o['viewers'] for o in order_data])
        peak_viewers = max(o['viewers'] for o in order_data)

        return {
            "total_orders": total_orders,
            "total_gmv": total_gmv,
            "avg_order_value": avg_order_value,
            "peak_orders_per_30s": peak_orders,
            "avg_viewers": avg_viewers,
            "peak_viewers": peak_viewers,
            "conversion_rate": (total_orders / (avg_viewers * len(order_data) / 120)) * 100 if avg_viewers > 0 else 0
        }

    def find_order_surges(
        self,
        order_data: List[Dict[str, Any]],
        threshold: float = 2.0
    ) -> List[Dict[str, Any]]:
        if len(order_data) < 5:
            return []

        order_counts = [o['order_count'] for o in order_data]
        rolling_mean = pd.Series(order_counts).rolling(window=5, min_periods=1).mean()
        rolling_std = pd.Series(order_counts).rolling(window=5, min_periods=1).std()

        surges = []
        for i, order in enumerate(order_data):
            if rolling_std.iloc[i] > 0:
                z_score = (order['order_count'] - rolling_mean.iloc[i]) / rolling_std.iloc[i]
                if z_score > threshold:
                    surges.append({
                        "timestamp": order['timestamp'],
                        "seconds": order['seconds'],
                        "order_count": order['order_count'],
                        "z_score": float(z_score),
                        "expected": float(rolling_mean.iloc[i])
                    })

        return surges

    def align_transcript_with_orders(
        self,
        transcript_segments: List[Dict[str, Any]],
        order_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        aligned = []
        for segment in transcript_segments:
            seg_start = segment['start']
            seg_end = segment['end']

            orders_in_segment = [
                o for o in order_data
                if seg_start <= o['seconds'] <= seg_end
            ]

            total_orders = sum(o['order_count'] for o in orders_in_segment)
            total_gmv = sum(o['gmv'] for o in orders_in_segment)
            avg_viewers = np.mean([o['viewers'] for o in orders_in_segment]) if orders_in_segment else 0

            aligned.append({
                **segment,
                "order_count": total_orders,
                "gmv": total_gmv,
                "avg_viewers": avg_viewers
            })

        return aligned
