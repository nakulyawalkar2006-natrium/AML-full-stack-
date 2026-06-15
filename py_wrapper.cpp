#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "fraudEngine.h"

namespace py = pybind11;

PYBIND11_MODULE(aml_engine,m)
{
    m.doc()="High-Performance Anti-Money Laundering Graph Analytics Microservice";

    py::enum_<RISKTIER>(m,"RISKTIER")
        .value("LOW",LOW)
        .value("MEDIUM",MEDIUM)
        .value("HIGH",HIGH)
        .export_values();

    py::enum_<AccountStatus>(m,"AccountStatus")
        .value("ACTIVE",ACTIVE)
        .value("SUSPENDED",SUSPENDED)
        .value("CLOSED",CLOSED)
        .export_values();
    
    py::class_<transaction>(m,"Transaction")
        .def(py::init<uint64_t,uint32_t,uint32_t,double,uint32_t>())
        .def_readwrite("transaction_id",&transaction::transaction_id)
        .def_readwrite("source_id",&transaction::source_id)
        .def_readwrite("destination_id",&transaction::destination_id)
        .def_readwrite("amount",&transaction::amount)
        .def_readwrite("timestamp",&transaction::timestamp);
       
    py::class_<account>(m,"Account")
        .def(py::init<>())
        .def_readwrite("account_no",&account::account_no)
        .def_readwrite("risk_status",&account::risk_status)
        .def_readwrite("account_status",&account::account_status)
        .def_readwrite("outgoing_txn",&account::outgoing_txn)
        .def_readwrite("txn_count",&account::txn_count)
        .def_readwrite("running_mean",&account::running_mean)
        .def_readwrite("running_m2",&account::running_m2);
        
    py::class_<BankGraph>(m,"BankGraph")
        .def(py::init<>())
        .def("addAccount",&BankGraph::addAccount,py::arg("account_no"),py::arg("risk_status")=LOW)
        .def("insertTransaction",&BankGraph::insertTransaction)
        .def("updateAccountStatus",&BankGraph::updateAccountStatus)
        .def("accountExits",&BankGraph::accountExits)
        .def("canTransact",&BankGraph::canTransact)
        .def("getAccount",&BankGraph::getAccount)
        .def("getOutgoingTransactions",&BankGraph::getOutgoingTransactions)
        .def("getAllAccountNo",&BankGraph::getAllAccountNo);
        
    py::class_<FraudEngine>(m,"FraudEngine")
        .def_static("detectSmurfing",&FraudEngine::detectSmurfing)
        .def_static("detectCircularLaundering",&FraudEngine::detectCircularLaundering)
        .def_static("detectLayeringPath",&FraudEngine::detectLayeringPath)
        .def_static("calculateAndUpdateZScore",&FraudEngine::calculateAndUpdateZScore)
        .def_static("calculateProximityRisk",&FraudEngine::calculateProximityRisk);

}