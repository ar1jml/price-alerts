import { ref } from 'vue'

export function createMockAlerts() {
  return [
    {
      id: 1,
      product: 'Apple AirPods Pro',
      store: 'Amazon',
      type: 'drop',
      price: 199.99,
      percentage: 13.04,
      message: 'Price dropped from $229.99 to $199.99',
      time: '10 minutes ago',
      read: false,
    },
    {
      id: 2,
      product: 'Samsung Galaxy S24',
      store: 'Walmart',
      type: 'drop',
      price: 699.99,
      percentage: 6.67,
      message: 'Price dropped from $749.99 to $699.99',
      time: '35 minutes ago',
      read: false,
    },
    {
      id: 3,
      product: 'Sony WH-1000XM5',
      store: 'Best Buy',
      type: 'increase',
      price: 349.99,
      percentage: 6.08,
      message: 'Price increased from $329.99 to $349.99',
      time: '1 hour ago',
      read: true,
    },
    {
      id: 4,
      product: 'Logitech MX Master 3S',
      store: 'Amazon',
      type: 'drop',
      price: 89.99,
      percentage: 10,
      message: 'Price dropped from $99.99 to $89.99',
      time: '2 hours ago',
      read: false,
    },
    {
      id: 5,
      product: 'Nintendo Switch OLED',
      store: 'eBay',
      type: 'increase',
      price: 319.99,
      percentage: 4.5,
      message: 'Price increased from $306.20 to $319.99',
      time: '3 hours ago',
      read: true,
    },
  ]
}

export const mockAlerts = ref(createMockAlerts())
