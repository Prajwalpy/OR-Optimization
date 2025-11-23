"""
ML-based surgical case duration prediction

Uses XGBoost to predict case duration based on:
- Surgeon ID
- Procedure/CPT code
- Patient demographics (BMI, Age)
- Historical performance

Author: OpMed AI Team
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import pickle
from pathlib import Path

try:
    from xgboost import XGBRegressor
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False
    print("⚠️ XGBoost not installed. Install with: pip install xgboost")

from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import LabelEncoder


@dataclass
class PredictionResult:
    """Container for duration prediction results"""
    predicted_minutes: float
    confidence_interval_lower: float
    confidence_interval_upper: float
    prediction_std: float
    feature_importance: Dict[str, float]
    model_accuracy: float  # R² score


class DurationPredictor:
    """
    ML-based surgical case duration predictor
    
    Learns from historical case data to predict:
    - Expected duration (point estimate)
    - Confidence intervals (uncertainty quantification)
    - Feature importance (which factors matter most)
    
    Features used:
    - Surgeon ID (encoded)
    - Procedure/CPT code (encoded)
    - Patient BMI (continuous)
    - Patient Age (continuous)
    - Day of week (encoded)
    - Time of day (continuous)
    - Case complexity indicator (optional)
    """
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize duration predictor
        
        Args:
            model_path: Path to saved model file (loads if exists)
        """
        if not XGBOOST_AVAILABLE:
            raise ImportError("XGBoost required. Install: pip install xgboost")
        
        self.model = None
        self.encoders = {}
        self.feature_names = []
        self.trained = False
        self.performance_metrics = {}
        
        if model_path and Path(model_path).exists():
            self.load_model(model_path)
    
    def prepare_features(self, df: pd.DataFrame, fit_encoders: bool = False) -> pd.DataFrame:
        """
        Prepare features for training or prediction
        
        Args:
            df: Raw data with columns [surgeon, procedure, bmi, age, duration_minutes, etc.]
            fit_encoders: If True, fit new encoders (for training); if False, use existing
        
        Returns:
            DataFrame with encoded features ready for model
        """
        df = df.copy()
        
        # Categorical features to encode
        categorical_features = ['surgeon', 'procedure']
        
        for feature in categorical_features:
            if feature in df.columns:
                if fit_encoders:
                    # Create new encoder
                    encoder = LabelEncoder()
                    df[f'{feature}_encoded'] = encoder.fit_transform(df[feature].astype(str))
                    self.encoders[feature] = encoder
                else:
                    # Use existing encoder
                    if feature not in self.encoders:
                        raise ValueError(f"Encoder for {feature} not found. Train model first.")
                    
                    # Handle unknown categories
                    encoder = self.encoders[feature]
                    known_categories = set(encoder.classes_)
                    df[feature] = df[feature].astype(str).apply(
                        lambda x: x if x in known_categories else encoder.classes_[0]
                    )
                    df[f'{feature}_encoded'] = encoder.transform(df[feature])
        
        # Numerical features
        if 'bmi' not in df.columns:
            df['bmi'] = 25.0  # Default BMI if missing
        
        if 'age' not in df.columns:
            df['age'] = 50.0  # Default age if missing
        
        # Time-based features
        if 'scheduled_start' in df.columns:
            df['scheduled_start'] = pd.to_datetime(df['scheduled_start'])
            df['day_of_week'] = df['scheduled_start'].dt.dayofweek
            df['hour_of_day'] = df['scheduled_start'].dt.hour + df['scheduled_start'].dt.minute / 60
        else:
            df['day_of_week'] = 2  # Default Wednesday
            df['hour_of_day'] = 8.0  # Default 8 AM
        
        # Case complexity (if available)
        if 'complexity' in df.columns:
            complexity_map = {'low': 1, 'medium': 2, 'high': 3}
            df['complexity_encoded'] = df['complexity'].map(complexity_map).fillna(2)
        else:
            df['complexity_encoded'] = 2  # Default medium
        
        # Select final features
        feature_cols = [
            'surgeon_encoded',
            'procedure_encoded',
            'bmi',
            'age',
            'day_of_week',
            'hour_of_day',
            'complexity_encoded'
        ]
        
        # Filter to available features
        feature_cols = [col for col in feature_cols if col in df.columns]
        
        if fit_encoders:
            self.feature_names = feature_cols
        
        return df[feature_cols]
    
    def train(self, 
              historical_data: pd.DataFrame,
              target_col: str = 'duration_minutes',
              test_size: float = 0.2,
              random_state: int = 42) -> Dict:
        """
        Train XGBoost model on historical case data
        
        Args:
            historical_data: DataFrame with columns [surgeon, procedure, bmi, age, duration_minutes, ...]
            target_col: Column name for actual duration
            test_size: Fraction of data for validation
            random_state: Random seed for reproducibility
        
        Returns:
            Dictionary with training metrics
        """
        print(f"\n{'='*60}")
        print("TRAINING DURATION PREDICTION MODEL")
        print(f"{'='*60}")
        print(f"Training samples: {len(historical_data)}")
        
        # Prepare features
        X = self.prepare_features(historical_data, fit_encoders=True)
        y = historical_data[target_col]
        
        # Train/test split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state
        )
        
        print(f"Train set: {len(X_train)} samples")
        print(f"Test set: {len(X_test)} samples")
        
        # Train XGBoost model
        self.model = XGBRegressor(
            n_estimators=200,
            max_depth=6,
            learning_rate=0.1,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=random_state,
            objective='reg:squarederror'
        )
        
        print("\nTraining XGBoost model...")
        self.model.fit(X_train, y_train)
        
        # Evaluate
        y_pred_train = self.model.predict(X_train)
        y_pred_test = self.model.predict(X_test)
        
        metrics = {
            'train_mae': mean_absolute_error(y_train, y_pred_train),
            'test_mae': mean_absolute_error(y_test, y_pred_test),
            'train_rmse': np.sqrt(mean_squared_error(y_train, y_pred_train)),
            'test_rmse': np.sqrt(mean_squared_error(y_test, y_pred_test)),
            'train_r2': r2_score(y_train, y_pred_train),
            'test_r2': r2_score(y_test, y_pred_test)
        }
        
        self.performance_metrics = metrics
        self.trained = True
        
        print("\n✅ Training Complete!")
        print(f"\nPerformance Metrics:")
        print(f"  Test MAE:  {metrics['test_mae']:.1f} minutes")
        print(f"  Test RMSE: {metrics['test_rmse']:.1f} minutes")
        print(f"  Test R²:   {metrics['test_r2']:.3f}")
        
        # Feature importance
        importance = self.model.feature_importances_
        feature_importance = dict(zip(self.feature_names, importance))
        
        print(f"\nFeature Importance:")
        for feat, imp in sorted(feature_importance.items(), key=lambda x: x[1], reverse=True):
            print(f"  {feat:20s}: {imp:.3f}")
        
        return metrics
    
    def predict(self, 
                case_data: pd.DataFrame,
                confidence_level: float = 0.95) -> List[PredictionResult]:
        """
        Predict duration for new cases
        
        Args:
            case_data: DataFrame with same features as training data
            confidence_level: Confidence level for prediction intervals (default 95%)
        
        Returns:
            List of PredictionResult objects
        """
        if not self.trained:
            raise ValueError("Model not trained. Call train() first.")
        
        # Prepare features
        X = self.prepare_features(case_data, fit_encoders=False)
        
        # Predict
        predictions = self.model.predict(X)
        
        # Estimate uncertainty (using quantile regression approximation)
        # For simplicity, use residual standard deviation from training
        if hasattr(self, 'performance_metrics'):
            prediction_std = self.performance_metrics.get('test_rmse', 15.0)
        else:
            prediction_std = 15.0  # Default
        
        # Calculate confidence intervals (assuming normal distribution)
        from scipy import stats
        z_score = stats.norm.ppf((1 + confidence_level) / 2)
        
        results = []
        feature_importance = dict(zip(self.feature_names, self.model.feature_importances_))
        
        for pred in predictions:
            result = PredictionResult(
                predicted_minutes=float(pred),
                confidence_interval_lower=float(max(0, pred - z_score * prediction_std)),
                confidence_interval_upper=float(pred + z_score * prediction_std),
                prediction_std=prediction_std,
                feature_importance=feature_importance,
                model_accuracy=self.performance_metrics.get('test_r2', 0.0)
            )
            results.append(result)
        
        return results
    
    def predict_single(self,
                      surgeon: str,
                      procedure: str,
                      bmi: float = 25.0,
                      age: float = 50.0,
                      day_of_week: int = 2,
                      hour_of_day: float = 8.0,
                      complexity: str = 'medium') -> PredictionResult:
        """
        Predict duration for a single case
        
        Args:
            surgeon: Surgeon ID
            procedure: Procedure/CPT code
            bmi: Patient BMI
            age: Patient age
            day_of_week: 0=Monday, 6=Sunday
            hour_of_day: Hour (0-24, can be decimal)
            complexity: 'low', 'medium', or 'high'
        
        Returns:
            PredictionResult object
        """
        case_df = pd.DataFrame([{
            'surgeon': surgeon,
            'procedure': procedure,
            'bmi': bmi,
            'age': age,
            'day_of_week': day_of_week,
            'hour_of_day': hour_of_day,
            'complexity': complexity
        }])
        
        results = self.predict(case_df)
        return results[0]
    
    def save_model(self, filepath: str):
        """Save trained model and encoders to disk"""
        if not self.trained:
            raise ValueError("No trained model to save")
        
        model_data = {
            'model': self.model,
            'encoders': self.encoders,
            'feature_names': self.feature_names,
            'performance_metrics': self.performance_metrics
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
        
        print(f"✅ Model saved to {filepath}")
    
    def load_model(self, filepath: str):
        """Load trained model and encoders from disk"""
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
        
        self.model = model_data['model']
        self.encoders = model_data['encoders']
        self.feature_names = model_data['feature_names']
        self.performance_metrics = model_data['performance_metrics']
        self.trained = True
        
        print(f"✅ Model loaded from {filepath}")
        print(f"   Test R²: {self.performance_metrics.get('test_r2', 'N/A')}")
    
    def get_surgeon_stats(self, historical_data: pd.DataFrame) -> pd.DataFrame:
        """
        Get performance statistics by surgeon
        
        Returns DataFrame with columns:
        - surgeon: Surgeon ID
        - avg_duration: Average case duration
        - std_duration: Standard deviation
        - num_cases: Number of cases
        - avg_variance: Average deviation from predicted
        """
        stats = historical_data.groupby('surgeon').agg({
            'duration_minutes': ['mean', 'std', 'count']
        }).round(1)
        
        stats.columns = ['avg_duration', 'std_duration', 'num_cases']
        stats = stats.reset_index()
        
        return stats


# Example usage and testing
if __name__ == "__main__":
    print("Duration Predictor Module")
    print("=" * 60)
    
    if not XGBOOST_AVAILABLE:
        print("❌ XGBoost not available. Install with: pip install xgboost")
    else:
        print("✅ XGBoost available")
        
        # Generate synthetic training data
        np.random.seed(42)
        
        surgeons = ['DR_001', 'DR_002', 'DR_003', 'DR_004', 'DR_005']
        procedures = ['CPT_001', 'CPT_002', 'CPT_003', 'CPT_004']
        
        # Surgeon speed factors (some are faster)
        surgeon_speed = {
            'DR_001': 0.9,  # Fast
            'DR_002': 1.0,  # Average
            'DR_003': 1.1,  # Slow
            'DR_004': 0.95,
            'DR_005': 1.05
        }
        
        # Procedure base durations
        procedure_duration = {
            'CPT_001': 60,
            'CPT_002': 90,
            'CPT_003': 120,
            'CPT_004': 150
        }
        
        # Generate 500 historical cases
        data = []
        for _ in range(500):
            surgeon = np.random.choice(surgeons)
            procedure = np.random.choice(procedures)
            bmi = np.random.normal(28, 5)
            age = np.random.normal(55, 15)
            
            # Base duration from procedure
            base_duration = procedure_duration[procedure]
            
            # Adjust for surgeon speed
            duration = base_duration * surgeon_speed[surgeon]
            
            # Adjust for BMI (higher BMI = slightly longer)
            duration *= (1 + (bmi - 25) * 0.01)
            
            # Adjust for age (older = slightly longer)
            duration *= (1 + (age - 50) * 0.005)
            
            # Add random noise
            duration += np.random.normal(0, 10)
            duration = max(30, duration)  # Minimum 30 minutes
            
            data.append({
                'surgeon': surgeon,
                'procedure': procedure,
                'bmi': bmi,
                'age': age,
                'duration_minutes': duration
            })
        
        df = pd.DataFrame(data)
        
        print(f"\nGenerated {len(df)} synthetic cases")
        print(f"Surgeons: {df['surgeon'].nunique()}")
        print(f"Procedures: {df['procedure'].nunique()}")
        
        # Train model
        predictor = DurationPredictor()
        metrics = predictor.train(df)
        
        # Test prediction
        print(f"\n{'='*60}")
        print("TESTING PREDICTIONS")
        print(f"{'='*60}")
        
        test_case = predictor.predict_single(
            surgeon='DR_001',
            procedure='CPT_003',
            bmi=30.0,
            age=65.0
        )
        
        print(f"\nTest Case:")
        print(f"  Surgeon: DR_001 (fast)")
        print(f"  Procedure: CPT_003 (base 120 min)")
        print(f"  BMI: 30.0")
        print(f"  Age: 65")
        print(f"\nPrediction:")
        print(f"  Expected: {test_case.predicted_minutes:.1f} minutes")
        print(f"  95% CI: [{test_case.confidence_interval_lower:.1f}, {test_case.confidence_interval_upper:.1f}]")
        print(f"  Model R²: {test_case.model_accuracy:.3f}")
