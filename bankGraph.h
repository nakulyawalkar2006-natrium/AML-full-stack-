#ifndef BANKGRAPH_H
#define BANKGRAPH_H

#include"types.h"

class BankGraph{
    private:
    unordered_map<uint32_t,account_node> graph;
    public:
    BankGraph() {}

    void addAccount(uint32_t account_no,RISKTIER risk_status);
    void insertTransaction(uint64_t txn_id,uint32_t src,uint32_t dest,double amount,uint32_t timestamp);
    void updateAccountStatus(uint32_t account_no,AccountStatus new_status);

    bool accountExits(uint32_t account_no) const;
    bool canTransact(uint32_t account_no) const;
    const account& getAccount(uint32_t account_no) const;
    const vector<transaction>& getOutgoingTransactions(uint32_t account_no) const;
    vector<uint32_t> getAllAccountNo() const;
};

#endif