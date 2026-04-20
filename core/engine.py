import heapq
from datetime import datetime


# 添加了 Order 类来表示订单，包含订单号、智能体ID、买卖方向、价格、数量和下单时间。
# __lt__ 方法用于比较订单，确保买单按价格从高到低排序（价格相同时时间早的优先），卖单按价格从低到高排序（价格相同时时间早的优先）。
# __repr__ 方法用于方便地打印订单信息。
class Order:
    def __init__(self, order_id, agent_id, side, price, quantity):
        self.order_id = order_id
        self.agent_id = agent_id
        self.side = side  # 'buy' or 'sell'
        self.price = price
        self.quantity = quantity
        self.time = datetime.now()

    def __lt__(self, other):
        # 买方订单按价格从高到低排序，卖方订单按价格从低到高排序
        if self.side == "buy":
            return (self.price, -self.time.timestamp()) > (
                other.price,
                -other.time.timestamp(),
            )
        else:
            return (self.price, self.time.timestamp()) < (
                other.price,
                other.time.timestamp(),
            )

    def __repr__(self):
        return f"Order({self.order_id}, {self.agent_id}, {self.side}, {self.price}, {self.quantity}, {self.time})"


# 实现了 OrderBook 类，使用 heapq 模块来管理买单和卖单。
# 买单使用最大堆，卖单使用最小堆。add_order 方法用于将订单加入相应的堆中，并在 order_map 中记录以便快速查找。
# remove_order 方法用于移除订单，并重新调整堆结构。
# match_order 方法实现了核心撮合逻辑，支持部分成交。
class OrderBook:
    def __init__(self):
        self.buy_orders = []  # 最大堆
        self.sell_orders = []  # 最小堆
        self.order_map = {}  # 用于快速查找订单
        self.agents = {}  # 用于存储智能体实例

    def add_order(self, order):
        if order.side == "buy":
            heapq.heappush(self.buy_orders, order)
        else:
            heapq.heappush(self.sell_orders, order)
        self.order_map[order.order_id] = order

    def remove_order(self, order_id):
        order = self.order_map.pop(order_id, None)
        if order:
            if order.side == "buy":
                self.buy_orders.remove(order)
                heapq.heapify(self.buy_orders)
            else:
                self.sell_orders.remove(order)
                heapq.heapify(self.sell_orders)

    def get_agent_by_id(self, agent_id):
        return self.agents.get(agent_id, None)

    def match_order(self):
        # 核心撮合逻辑
        while self.buy_orders and self.sell_orders:
            best_buy = self.buy_orders[0]
            best_sell = self.sell_orders[0]

            if best_buy.price >= best_sell.price:  # 价格匹配
                trade_quantity = min(best_buy.quantity, best_sell.quantity)
                best_buy.quantity -= trade_quantity
                best_sell.quantity -= trade_quantity

                # 如果订单完全成交，则移除订单
                if best_buy.quantity == 0:
                    self.remove_order(best_buy.order_id)
                if best_sell.quantity == 0:
                    self.remove_order(best_sell.order_id)

                # 返回成交信息
                trade_info = {
                    "buyer": best_buy.agent_id,
                    "seller": best_sell.agent_id,
                    "price": best_sell.price,  # 成交价格取卖方价格
                    "quantity": trade_quantity,
                }

                return trade_info
            else:
                break
        return None


# 添加了测试用例，创建了三个订单并将其加入订单簿中。
# 通过调用 match_order 方法进行撮合，并打印撮合结果。
# 这些测试用例验证了 Order 和 OrderBook 类的功能是否按预期工作。
# 测试用例
if __name__ == "__main__":
    # 创建订单
    order1 = Order(1, "agent1", "buy", 100, 10)
    order2 = Order(2, "agent2", "sell", 90, 5)
    order3 = Order(3, "agent3", "sell", 100, 7)

    # 创建订单簿
    order_book = OrderBook()
    order_book.add_order(order1)
    order_book.add_order(order2)
    order_book.add_order(order3)

    # 撮合订单
    print("撮合结果:", order_book.match_order())
    print("撮合结果:", order_book.match_order())
