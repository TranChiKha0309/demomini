from flask import Flask, render_template, request, jsonify
import traceback

app = Flask(__name__)

# ==========================================
# 1. ANEMIC DOMAIN MODEL
# ==========================================
class AnemicOrder:
    def __init__(self, _id):
        self.id = _id
        self.items = []     # Public access
        self.status = "NEW" # Public access
        self.total = 0

class AnemicService:
    def add_item(self, order, name, price):
        # Logic nằm tại Service
        order.items.append({"name": name, "price": price})
        order.total += price
        return f"[Service] Added item: {name}. Updated Total: {order.total}"

    def pay(self, order):
        if order.status != "NEW":
            raise Exception("ServiceException: Order is not NEW")
        order.status = "PAID"
        return f"[Service] Changed status to PAID"

    # Hành động sai trái: Service can thiệp vào đơn đã PAID
    def force_add_item(self, order, name, price):
        # Không kiểm tra status -> Lỗi logic
        order.items.append({"name": name, "price": price})
        order.total += price
        return f"[Warning] Service forced add item: {name} (No status check)"

# ==========================================
# 2. RICH DOMAIN MODEL
# ==========================================
class RichOrder:
    def __init__(self, _id):
        self._id = _id
        self._items = []
        self._status = "NEW"
        self._total = 0

    def to_dict(self):
        return {
            "id": self._id,
            "items": self._items,
            "status": self._status,
            "total": self._total
        }

    # Logic nằm tại Entity
    def add_item(self, name, price):
        if self._status != "NEW":
            raise Exception("DomainException: Cannot add item to PAID order")
        
        self._items.append({"name": name, "price": price})
        self._total += price
        return f"[Entity] Added item: {name}. Internal state updated."

    def pay(self):
        if self._status != "NEW":
            raise Exception("DomainException: Order state invalid for payment")
        self._status = "PAID"
        return f"[Entity] Status changed to PAID"

class RichService:
    def add_item(self, order, name, price):
        return order.add_item(name, price)

    def pay(self, order):
        return order.pay()

# ==========================================
# INFRASTRUCTURE
# ==========================================
db = {
    "anemic": AnemicOrder(1),
    "rich": RichOrder(2)
}

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/action', methods=['POST'])
def action():
    data = request.json
    mode = data.get('mode')
    act = data.get('action')
    
    log = ""
    status = "OK"
    
    try:
        if act == 'reset':
            db['anemic'] = AnemicOrder(1)
            db['rich'] = RichOrder(2)
            return jsonify({"status": "OK", "log": "System State Reset."})

        if mode == 'anemic':
            order = db['anemic']
            srv = AnemicService()
            if act == 'add': log = srv.add_item(order, "Product A", 100)
            elif act == 'pay': log = srv.pay(order)
            elif act == 'fail_test': log = srv.force_add_item(order, "Product B", 50)
            
        else: # Rich
            order = db['rich']
            srv = RichService()
            if act == 'add': log = srv.add_item(order, "Product A", 100)
            elif act == 'pay': log = srv.pay(order)
            elif act == 'fail_test': log = order.add_item("Product B", 50) 

    except Exception as e:
        log = str(e)
        status = "ERROR"

    return jsonify({
        "status": status,
        "log": log,
        "anemic": vars(db['anemic']),
        "rich": db['rich'].to_dict()
    })

@app.route('/state')
def get_state():
    return jsonify({
        "anemic": vars(db['anemic']),
        "rich": db['rich'].to_dict()
    })

if __name__ == '__main__':
    app.run(debug=True, port=5000)