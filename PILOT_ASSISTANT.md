# Pilot — Context-Aware Business Assistant

**Endpoint:** `POST /pilot/ask` ([pilot.py](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/backend/api/pilot.py))  
**UI Component:** [pilot-panel.tsx](file:///c:/Users/jasma/Downloads/Order%20Pilot%20AI/frontend/components/pilot-panel.tsx)  

## Architecture
- **Zero-Cost Hybrid:** Works out of the box using deterministic English/Hindi/Hinglish intent matching and verified database queries (`mode: "deterministic"`). No paid AI key required.
- **Context-Aware:** Accepts `page`, `order_id`, and `customer_id` from the active screen.
- **Interactive Actions:** Returns structured action buttons (`Review pending orders`, `Open oldest`, `Draft clarification`, `Show unmatched only`, `Start walkthrough`) rather than plain text.
- **Guided Walkthroughs:** Multi-step interactive guidance (`Import your product catalogue`, `Process a customer order`) with step-by-step navigation and Skip/Finish controls.
