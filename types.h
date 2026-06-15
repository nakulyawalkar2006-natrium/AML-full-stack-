#ifndef TYPES_H
#define TYPES_H

#include<iostream>
#include <bits/stdc++.h>
using namespace std;

typedef enum{LOW,MEDIUM,HIGH} RISKTIER;
typedef enum{ACTIVE,SUSPENDED,CLOSED} AccountStatus;

typedef struct transaction_edge{
    uint64_t transaction_id;
    uint32_t source_id;
    uint32_t destination_id;
    double amount;
    uint32_t timestamp;
} transaction;

typedef struct account_node{
    uint32_t account_no;
    RISKTIER risk_status;
    AccountStatus account_status;
    vector<transaction> outgoing_txn;

    uint64_t txn_count=0;
    double running_mean=0.0;
    double running_m2=0.0;  // sum of squares of differences
}account;

#endif
