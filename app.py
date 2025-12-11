import json
import os
from flask import Flask, request, jsonify, send_from_directory
from datetime import datetime

app = Flask(__name__, static_folder='web', static_url_path='')

DATA_DIR = 'data'
INVENTORY_FILE = os.path.join(DATA_DIR, 'inventory.json')
USERS_FILE = os.path.join(DATA_DIR, 'users.json') 
CUSTOMERS_FILE = os.path.join(DATA_DIR, 'customers.json') 
ORDERS_DIR = os.path.join(DATA_DIR, 'orders')

# --- Helper Functions ---

def read_data(file_path):
    """Reads JSON data from a file."""
    if not os.path.exists(file_path):
        return []
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except json.JSONDecodeError:
        return []

def write_data(file_path, data):
    """Writes JSON data to a file."""
    with open(file_path, 'w') as f:
        json.dump(data, f, indent=4)

def init_app():
    """Initializes necessary directories and files."""
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)
    if not os.path.exists(ORDERS_DIR):
        os.makedirs(ORDERS_DIR)
    if not os.path.exists(INVENTORY_FILE):
        write_data(INVENTORY_FILE, [])
    if not os.path.exists(USERS_FILE):
        write_data(USERS_FILE, [{'username': 'admin', 'password': 'password123'}])
    if not os.path.exists(CUSTOMERS_FILE):
        write_data(CUSTOMERS_FILE, [])

init_app()

# --- HTML Page Routes ---

@app.route('/')
def index():
    """Serves the main customer-facing page."""
    return send_from_directory('web', 'index.html')

@app.route('/admin')
def admin():
    """Serves the admin login/dashboard page."""
    return send_from_directory('web', 'admin.html')

@app.route('/invoice')
def invoice():
    """Serves the printable invoice page."""
    return send_from_directory('web', 'invoice.html')

@app.route('/login')
def login_page():
    """Serves the new customer login/signup page."""
    return send_from_directory('web', 'login.html')



# --- Admin Auth ---
@app.route('/api/login', methods=['POST'])
def admin_login():
    """Handles admin login."""
    data = request.json
    users = read_data(USERS_FILE)
    for user in users:
        if user['username'] == data['username'] and user['password'] == data['password']:
            return jsonify({'success': True, 'message': 'Admin login successful'})
    return jsonify({'success': False, 'message': 'Invalid admin credentials'}), 401

# --- NEW: Customer Auth APIs ---
@app.route('/api/customer/signup', methods=['POST'])
def customer_signup():
    data = request.json
    customers = read_data(CUSTOMERS_FILE)
    
    # Check if user already exists
    if any(c['username'] == data['username'] for c in customers):
        return jsonify({'success': False, 'message': 'Username already exists'}), 400
        
    # In a real app, HASH this password!
    new_customer = {
        'username': data['username'],
        'password': data['password'],
        'name': data['name']
    }
    customers.append(new_customer)
    write_data(CUSTOMERS_FILE, customers)
    return jsonify({'success': True, 'message': 'Signup successful', 'user': new_customer}), 201

@app.route('/api/customer/login', methods=['POST'])
def customer_login():
    data = request.json
    customers = read_data(CUSTOMERS_FILE)
    
    for customer in customers:
        if customer['username'] == data['username'] and customer['password'] == data['password']:
            return jsonify({'success': True, 'message': 'Login successful', 'user': customer})
            
    return jsonify({'success': False, 'message': 'Invalid username or password'}), 401

# --- Inventory ---
@app.route('/api/inventory', methods=['GET'])
def get_inventory():
    inventory = read_data(INVENTORY_FILE)
    return jsonify(inventory)


@app.route('/api/inventory/add', methods=['POST'])
def add_item():
    data = request.json
    inventory = read_data(INVENTORY_FILE)
    new_id = max([item.get('id', 0) for item in inventory] + [0]) + 1
    new_item = {
        "id": new_id, "name": data['name'], "price": float(data['price']),
        "quantity": int(data['quantity']), "category": data['category']
    }
    inventory.append(new_item)
    write_data(INVENTORY_FILE, inventory)
    return jsonify({'success': True, 'item': new_item}), 201

@app.route('/api/inventory/update', methods=['POST'])
def update_item():
    data = request.json; inventory = read_data(INVENTORY_FILE); item_found = False
    for i, item in enumerate(inventory):
        if item['id'] == int(data['id']):
            inventory[i] = {"id": int(data['id']), "name": data['name'], "price": float(data['price']), "quantity": int(data['quantity']), "category": data['category']}
            item_found = True; break
    if item_found: write_data(INVENTORY_FILE, inventory); return jsonify({'success': True, 'item': inventory[i]})
    else: return jsonify({'success': False, 'message': 'Item not found'}), 404

@app.route('/api/inventory/delete', methods=['POST'])
def delete_item():
    data = request.json; inventory = read_data(INVENTORY_FILE); original_len = len(inventory)
    inventory = [item for item in inventory if item['id'] != int(data['id'])]
    if len(inventory) < original_len: write_data(INVENTORY_FILE, inventory); return jsonify({'success': True, 'message': 'Item deleted'})
    else: return jsonify({'success': False, 'message': 'Item not found'}), 404


@app.route('/api/checkout', methods=['POST'])
def checkout():
    data = request.json
    cart = data.get('cart', [])
    username = data.get('username', 'Guest') 
    
    inventory = read_data(INVENTORY_FILE)
    inventory_dict = {item['id']: item for item in inventory}
    
    total_amount = 0
    order_items = []
    
    for cart_item in cart:
        item_id = cart_item['id']
        quantity = cart_item['quantity']
        
        if item_id not in inventory_dict:
            return jsonify({'success': False, 'message': f'Item ID {item_id} not found.'}), 400
        
        stock_item = inventory_dict[item_id]
        
        if stock_item['quantity'] < quantity:
            return jsonify({'success': False, 'message': f'Not enough stock for {stock_item["name"]}.'}), 400
        
        total_amount += stock_item['price'] * quantity
        order_items.append({'name': stock_item['name'], 'price': stock_item['price'], 'quantity': quantity})
        stock_item['quantity'] -= quantity

    write_data(INVENTORY_FILE, list(inventory_dict.values()))
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    order_filename = f'order_{timestamp}.json'
    order_data = {
        'orderId': timestamp,
        'username': username, 
        'items': order_items,
        'totalAmount': total_amount,
        'date': datetime.now().isoformat()
    }
    write_data(os.path.join(ORDERS_DIR, order_filename), order_data)
    
    return jsonify({'success': True, 'order': order_data})


@app.route('/api/orders', methods=['GET'])
def get_orders():
    
    all_orders = []
    for filename in sorted(os.listdir(ORDERS_DIR), reverse=True):
        if filename.endswith('.json'):
            order_data = read_data(os.path.join(ORDERS_DIR, filename))
            all_orders.append(order_data)
            
    return jsonify(all_orders)

@app.route('/my-orders')
def my_orders_page():
    """Serves the new customer 'My Orders' page."""
    return send_from_directory('web', 'orders.html')


@app.route('/api/customer/orders', methods=['POST'])
def get_customer_orders():
    data = request.json
    username = data.get('username')
    
    if not username:
        return jsonify({'success': False, 'message': 'Username required'}), 400

    customer_orders = []
    for filename in sorted(os.listdir(ORDERS_DIR), reverse=True):
        if filename.endswith('.json'):
            order_data = read_data(os.path.join(ORDERS_DIR, filename))
            if order_data.get('username') == username:
                customer_orders.append(order_data)
            
    return jsonify({'success': True, 'orders': customer_orders})

if __name__ == '__main__':
    app.run(debug=True, port=5000)