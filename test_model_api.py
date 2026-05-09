import requests
import json

BASE_URL = "http://localhost:8000/api"

def test_models_endpoint():
    """Test the /api/models endpoint"""
    print("\n🔍 Testing /api/models endpoint...")
    response = requests.get(f"{BASE_URL}/models")
    if response.status_code == 200:
        models = response.json()
        print(f"✅ Found {len(models)} models:")
        for model in models:
            print(f"   - {model['name']} ({model['type']})")
            print(f"     Status: {model['status']}")
            print(f"     Accuracy: {model.get('accuracy', 'N/A')}")
    else:
        print(f"❌ Error: {response.status_code}")
    return response.json()

def test_model_metrics(model_type):
    """Test the /api/models/{model_type}/metrics endpoint"""
    print(f"\n🔍 Testing /api/models/{model_type}/metrics endpoint...")
    response = requests.get(f"{BASE_URL}/models/{model_type}/metrics")
    if response.status_code == 200:
        metrics = response.json()
        print(f"✅ Got metrics for {model_type}:")
        print(f"   Test Accuracy: {metrics['test_accuracy']:.4f}")
        print(f"   Precision: {metrics['precision']:.4f}")
        print(f"   Recall: {metrics['recall']:.4f}")
        print(f"   F1 Score: {metrics['f1_score']:.4f}")
        print(f"   Test Samples: {metrics['predictions_count']}")
        print(f"   Last Trained: {metrics['last_prediction_time']}")
    else:
        print(f"❌ Error: {response.status_code} - {response.text}")
    return response.json() if response.status_code == 200 else None

if __name__ == "__main__":
    print("=" * 60)
    print("🧪 Testing Model Training API Endpoints")
    print("=" * 60)
    
    # Test models list
    models = test_models_endpoint()
    
    # Test metrics for each model type
    for model_type in ['RandomForest', 'XGBoost']:
        test_model_metrics(model_type)
    
    print("\n" + "=" * 60)
    print("✅ All tests complete!")
    print("=" * 60)
