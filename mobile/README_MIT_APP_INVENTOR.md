# BiteBox Mobile App — MIT App Inventor Guide

This guide explains how **Student 3** builds the **BiteBox Coffee Shop** mobile app in **MIT App Inventor** (`https://ai2.appinventor.mit.edu/`) and connects it to the Dockerized backend API.

## 1. Designer Components (Screen1)
Create a new project named **`BiteBox`** and add these components:
1. **Label (`lblTitle`)**: Text = `BiteBox Quick-Order`
2. **TextBox (`txtBaseUrl`)**: Default Text = `http://<YOUR_LAPTOP_IP>:8000` (e.g. `http://192.168.1.25:8000` — your phone and laptop must be on the same Wi-Fi!)
3. **Button (`btnLoadMenu`)**: Text = `Refresh Menu`
4. **ListView (`listMenu`)**: Displays menu items (`id - name - RM price (Stock: X)`)
5. **TextBox (`txtCustomerName`)**: Hint = `Your Name`
6. **TextBox (`txtPickupTime`)**: Hint = `Pickup Time (HH:MM, e.g. 22:30)`
7. **TextBox (`txtQuantity`)**: NumbersOnly = checked, Text = `1`
8. **Button (`btnPlaceOrder`)**: Text = `Place Order`
9. **Button (`btnToggleSoldOut`)**: Text = `Mark Selected Sold Out` (Operator toggle)
10. **TextBox (`txtOrderId`)**: Hint = `Order ID to Check`
11. **Button (`btnCheckStatus`)**: Text = `Check Order Status`
12. **Label (`lblStatus`)**: Shows confirmation, order total, or sold-out error
13. **Non-visible Components**:
    - `WebMenu` (`Web` component)
    - `WebOrder` (`Web` component)
    - `WebToggle` (`Web` component)
    - `WebStatus` (`Web` component)

## 2. Blocks Logic (API Calls)

### A. Load Daily Menu (`GET /menu`)
- **When `btnLoadMenu.Click`**:
  - Set `WebMenu.Url` to `join(txtBaseUrl.Text, "/menu")`
  - Call `WebMenu.Get`
- **When `WebMenu.GotText(url, responseCode, responseType, responseContent)`**:
  - Parse `responseContent` with `WebMenu.JsonTextDecodeWithDictionaries`
  - Loop through the JSON list, format each item (`id`, `name`, `price`, `stock_qty`, `is_available`), and set `listMenu.Elements`.

### B. Place Order (`POST /orders`)
- **When `btnPlaceOrder.Click`**:
  - Set `WebOrder.Url` to `join(txtBaseUrl.Text, "/orders")`
  - Set `WebOrder.RequestHeaders` to a list containing `["Content-Type", "application/json"]`
  - Build JSON body:
    ```json
    {"customer_name": "<txtCustomerName.Text>", "pickup_time": "<txtPickupTime.Text>", "items": [{"menu_item_id": <selected_id>, "quantity": <txtQuantity.Text>}]}
    ```
  - Call `WebOrder.PostText` with that JSON string.
- **When `WebOrder.GotText`**:
  - If `responseCode = 201`: Show `Order #<order_id> confirmed! Total: RM <total_amount>` in `lblStatus`.
  - If `responseCode = 409` or `400`: Decode `detail` from `responseContent` and display the sold-out / invalid pickup time message in `lblStatus`.

### C. Toggle Item Availability (`PATCH /menu/{id}/availability`)
- **When `btnToggleSoldOut.Click`**:
  - Set `WebToggle.Url` to `join(txtBaseUrl.Text, "/menu/", selected_id, "/availability")`
  - Set `WebToggle.RequestHeaders` to `[["Content-Type", "application/json"]]`
  - Call `WebToggle.PatchText` with `{"is_available": false, "stock_qty": 0}`
  - Refresh menu on `200 OK`.

### D. View Order Status (`GET /orders/{id}`)
- **When `btnCheckStatus.Click`**:
  - Set `WebStatus.Url` to `join(txtBaseUrl.Text, "/orders/", txtOrderId.Text)`
  - Call `WebStatus.Get`
  - Display `status` and `total_amount` in `lblStatus`.

## 3. Exporting `.aia` and `.apk` for GitHub & Testers
1. **Save source to GitHub**: In MIT App Inventor, click **Projects -> Export selected project (.aia) to my computer** and save as `mobile/BiteBox.aia`. Commit and push via a Pull Request!
2. **Build Android APK**: Click **Build -> Android App (.apk)**, install on team members' Android phones for testing, and attach the `.apk` to your GitHub Release / Submission Package.
