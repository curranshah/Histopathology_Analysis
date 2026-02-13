from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split

RESNET50_RANDOM_FOREST_CONFIG = {
    'n_estimators': 50,      # Number of trees
    'max_depth': 30,        # No limit on depth (trees grow fully)
    'min_samples_split' : 2,   # Minimum samples to split a node
    'min_samples_leaf' : 1,    # Minimum samples in a leaf
    'random_state' : 42,
    'n_jobs' : -1,             # Use all CPU cores
    'verbose' : 1              # Show progress
}