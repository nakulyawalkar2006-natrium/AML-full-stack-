#include"bankGraph.h"

void BankGraph::addAccount(uint32_t account_no,RISKTIER LOW)
{
    if(graph.find(account_no)==graph.end())
    {
        graph[account_no]=account{account_no,LOW,ACTIVE,{},0,0.0,0.0};
    }
}

void BankGraph::insertTransaction(uint64_t txn_id,uint32_t src,uint32_t dest,double amount,uint32_t timestamp)
{
    if(graph.find(src)==graph.end())
    {
        graph[src]=account{src,LOW,ACTIVE,{},0,0.0,0.0};
    }
    if(graph.find(dest)==graph.end())
    {
        graph[dest]=account{dest,LOW,ACTIVE,{},0,0.0,0.0};
    }

    if(graph[src].account_status!=ACTIVE)
    {
        cout<<"[Transaction Rejected] Source Account No. : "<<src<<" not ACTIVE\n";
        return;
    }
    if(graph[dest].account_status!=ACTIVE)
    {
        cout<<"[Transaction Rejected] Destination Account No. : "<<dest<<" not ACTIVE\n";
        return;
    }
    account& src_node=graph[src];
    src_node.txn_count++;
    double delta=amount-src_node.running_mean;
    src_node.running_mean+=(delta/src_node.txn_count);
    double delta2=amount-src_node.running_mean;
    src_node.running_m2+=delta*delta2;

    transaction txn{txn_id,src,dest,amount,timestamp};
    graph[src].outgoing_txn.push_back(txn);
}

void BankGraph::updateAccountStatus(uint32_t account_no,AccountStatus new_status)
{
    if(graph.find(account_no)!=graph.end())
    {
        graph[account_no].account_status=new_status;
    }
}

bool BankGraph::accountExits(uint32_t account_no) const
{
    if(graph.find(account_no)==graph.end())
    {
        return false;
    }
    return true;
}

bool BankGraph::canTransact(uint32_t account_no) const
{
    auto it=graph.find(account_no);
    if(it!=graph.end())
    {
        return it->second.account_status==ACTIVE;
    }
    return false;
}

const account& BankGraph::getAccount(uint32_t account_no) const
{
    auto it=graph.find(account_no);
    if(it!=graph.end())
    {
        return it->second;
    }
    throw runtime_error("Requested Account ID does not exist in graph database.");
}

const vector<transaction>& BankGraph::getOutgoingTransactions(uint32_t account_no) const
{
    auto it=graph.find(account_no);
    if(it!=graph.end())
    {
        return it->second.outgoing_txn;
    }

    static const vector<transaction> emt_vec;
    return emt_vec;
}

vector<uint32_t> BankGraph::getAllAccountNo() const
{
    vector<uint32_t> AccNos;
    AccNos.reserve(graph.size());
    for(auto it:graph)
    {
        AccNos.push_back(it.second.account_no);
    }

    return AccNos;
}