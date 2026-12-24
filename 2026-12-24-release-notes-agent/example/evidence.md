# Synthetic release evidence

## I31

    {"id": "I31", "title": "Filter the order list by warehouse", "kind": "Added", "public": true}

## I32

    {"id": "I32", "title": "CSV loses leading zeros", "kind": "Fixed", "public": true}

## I33

    {"id": "I33", "title": "Offer scheduled exports", "kind": "Added", "public": true}

## I34

    {"id": "I34", "title": "Reduce report latency", "kind": "Changed", "public": true}

## I35

    {"id": "I35", "title": "Clean up build cache", "kind": "Changed", "public": false}

## I36

    {"id": "I36", "title": "Keep filters during navigation", "kind": "Changed", "public": true}

## P71

    {"id": "P71", "issue": "I31", "merged": true, "note": "You can filter orders by warehouse."}

## P72

    {"id": "P72", "issue": "I32", "merged": true, "note": "CSV exports preserve leading zeros in postal codes."}

## P73

    {"id": "P73", "issue": "I33", "merged": true, "note": "You can schedule exports."}

## P74

    {"id": "P74", "issue": "I34", "merged": true, "note": "Reports load 80% faster."}

## P75

    {"id": "P75", "issue": "I35", "merged": true, "note": "Builds reuse cached dependencies."}

## P76

    {"id": "P76", "issue": "I36", "merged": true, "note": "Order filters persist when you return from a detail page."}

## P77

    {"id": "P77", "issue": "I31", "merged": true, "note": "You can filter orders by warehouse."}

## P78

    {"id": "P78", "issue": "I33", "merged": false, "note": "You can schedule weekly exports."}

## P79

    {"id": "P79", "issue": "I99", "merged": true, "note": "Offline mode is available."}

## C01

    {"id": "C01", "pr": "P71", "verified": "You can filter orders by warehouse."}

## C02

    {"id": "C02", "pr": "P72", "verified": "CSV exports preserve leading zeros in postal codes."}

## C03

    {"id": "C03", "pr": "P73", "verified": "You can schedule exports."}

## C04

    {"id": "C04", "pr": "P74", "verified": "Reports reuse cached totals."}

## C05

    {"id": "C05", "pr": "P75", "verified": "Builds reuse cached dependencies."}

## C06

    {"id": "C06", "pr": "P76", "verified": "Order filters persist when you return from a detail page."}

## C07

    {"id": "C07", "reverts": "C03"}

## C08

    {"id": "C08", "pr": "P77", "verified": "You can filter orders by warehouse."}
